"""QLoRA fine-tuning for StemMatrix.

Key properties:

* ChatML prompt format via ``tokenizer.apply_chat_template`` (falls back to
  the Qwen2.5 ChatML string in ``prompts.render_chatml``).
* Completion-only loss: prompt tokens are masked with ``-100`` so the model is
  trained on answers, not on copying the passage.
* FP16 autocast on T4-class GPUs (no BF16 requirement).
* Grouped train/valid files come from ``prepare_data.py`` (no chunk leakage).

Usage:
    python finetune/train_qlora.py --config finetune/config.kaggle.yaml
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import torch
import yaml
from datasets import Dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    DataCollatorForSeq2Seq,
    Trainer,
    TrainingArguments,
)

from prompts import DEFAULT_SYSTEM_PROMPT
from prompts import render_chatml
from prompts import system_prompt_for
from prompts import training_fields
from prompts import user_content


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")
    rows = [
        training_fields(json.loads(line))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not rows:
        raise ValueError(f"Dataset is empty: {path}")
    return rows


def build_messages(row: dict[str, Any], system_prompt: str) -> list[dict[str, str]]:
    fields = training_fields(row)
    return [
        {"role": "system", "content": system_prompt_for(fields, system_prompt)},
        {"role": "user", "content": user_content(fields)},
        {"role": "assistant", "content": str(fields.get("output", "")).strip()},
    ]


def render_prompt(tokenizer, messages: list[dict[str, str]]) -> str:
    if getattr(tokenizer, "chat_template", None):
        return tokenizer.apply_chat_template(
            messages[:2], tokenize=False, add_generation_prompt=True
        )
    return render_chatml(messages[:2], add_generation_prompt=True)


def render_full(tokenizer, messages: list[dict[str, str]]) -> str:
    if getattr(tokenizer, "chat_template", None):
        return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False)
    return render_chatml(messages, add_generation_prompt=False)


def conversation_length(row: dict[str, Any], tokenizer, system_prompt: str) -> int | None:
    messages = build_messages(row, system_prompt)
    if not messages[2]["content"]:
        return None
    full_text = render_full(tokenizer, messages)
    return len(tokenizer(full_text, add_special_tokens=False)["input_ids"])


def over_length_examples(
    rows: list[dict[str, Any]],
    tokenizer,
    system_prompt: str,
    max_seq_length: int,
) -> list[tuple[int, int]]:
    over: list[tuple[int, int]] = []
    for index, row in enumerate(rows):
        length = conversation_length(row, tokenizer, system_prompt)
        if length is not None and length > max_seq_length:
            over.append((index, length))
    return over


def reject_over_length(
    rows: list[dict[str, Any]],
    tokenizer,
    system_prompt: str,
    max_seq_length: int,
    allow_truncation: bool,
    split_name: str,
) -> int:
    over = over_length_examples(rows, tokenizer, system_prompt, max_seq_length)
    if over and not allow_truncation:
        longest = max(length for _index, length in over)
        raise SystemExit(
            f"{len(over)} {split_name} examples exceed max_seq_length {max_seq_length} "
            f"(longest {longest}). Pass --allow-truncation to keep left truncation."
        )
    return len(over)


def tokenize_example(
    row: dict[str, Any],
    tokenizer,
    system_prompt: str,
    max_seq_length: int,
    allow_truncation: bool = False,
) -> dict[str, list[int]] | None:
    messages = build_messages(row, system_prompt)
    if not messages[2]["content"]:
        return None

    prompt_text = render_prompt(tokenizer, messages)
    full_text = render_full(tokenizer, messages)

    prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
    full_ids = tokenizer(full_text, add_special_tokens=False)["input_ids"]

    # The rendered full conversation normally starts with the rendered prompt.
    # Fall back to the token-level common prefix if the template adds anything.
    mask_len = len(prompt_ids)
    if full_ids[:mask_len] != prompt_ids:
        mask_len = 0
        for left, right in zip(prompt_ids, full_ids):
            if left != right:
                break
            mask_len += 1

    answer_ids = full_ids[mask_len:]
    if not answer_ids:
        return None

    if len(full_ids) > max_seq_length and not allow_truncation:
        raise SystemExit(
            f"Example length {len(full_ids)} exceeds max_seq_length {max_seq_length}. "
            "Pass --allow-truncation to keep left truncation."
        )

    if allow_truncation and len(answer_ids) >= max_seq_length:
        answer_ids = answer_ids[: max_seq_length - 1]

    prompt_budget = max_seq_length - len(answer_ids)
    if allow_truncation and len(prompt_ids) > prompt_budget:
        # Keep the end of the prompt: the question and assistant header survive.
        prompt_ids = prompt_ids[-prompt_budget:]

    input_ids = prompt_ids + answer_ids
    labels = [-100] * len(prompt_ids) + answer_ids

    return {
        "input_ids": input_ids,
        "attention_mask": [1] * len(input_ids),
        "labels": labels,
    }


def build_dataset(
    rows: list[dict[str, Any]],
    tokenizer,
    system_prompt: str,
    max_seq_length: int,
    allow_truncation: bool = False,
) -> Dataset:
    features = []
    skipped = 0
    for row in rows:
        encoded = tokenize_example(
            row, tokenizer, system_prompt, max_seq_length, allow_truncation
        )
        if encoded is None:
            skipped += 1
            continue
        features.append(encoded)
    if not features:
        raise ValueError("No tokenizable examples were produced")
    if skipped:
        print(f"Skipped {skipped} empty examples")
    return Dataset.from_list(features)


def main() -> None:
    parser = argparse.ArgumentParser(description="QLoRA fine-tuning for StemMatrix")
    parser.add_argument("--config", default="finetune/config.yaml")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Tokenize a few examples and print length statistics, then exit",
    )
    parser.add_argument("--max-steps", type=int, default=-1)
    parser.add_argument(
        "--allow-truncation",
        action="store_true",
        help="Left-truncate prompts that exceed max_seq_length. Without this flag the run exits.",
    )
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)

    max_seq_length = int(config.get("max_seq_length", 1024))
    system_prompt = str(config.get("system_prompt") or DEFAULT_SYSTEM_PROMPT)

    tokenizer = AutoTokenizer.from_pretrained(config["model_name"])
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    print("Chat template:", "yes" if tokenizer.chat_template else "no (ChatML fallback)")

    train_rows = load_jsonl(config["train_file"])
    valid_rows = load_jsonl(config["validation_file"])
    print(f"Rows: train={len(train_rows)} valid={len(valid_rows)}")

    train_over = reject_over_length(
        train_rows, tokenizer, system_prompt, max_seq_length, args.allow_truncation, "train"
    )
    valid_over = reject_over_length(
        valid_rows, tokenizer, system_prompt, max_seq_length, args.allow_truncation, "valid"
    )
    if train_over or valid_over:
        print(f"Truncation allowed: train={train_over} valid={valid_over}")

    if args.dry_run:
        dataset = build_dataset(
            train_rows, tokenizer, system_prompt, max_seq_length, args.allow_truncation
        )
        lengths = sorted(len(ids) for ids in dataset["input_ids"])
        answer_counts = sorted(
            sum(1 for token in labels if token != -100)
            for labels in dataset["labels"]
        )
        print(f"Tokenized {len(dataset)} train rows")
        print(
            "input length p50/p90/p99/max:",
            lengths[len(lengths) // 2],
            lengths[int(len(lengths) * 0.9)],
            lengths[min(len(lengths) - 1, int(len(lengths) * 0.99))],
            lengths[-1],
        )
        print(
            "answer tokens min/p50/max:",
            answer_counts[0],
            answer_counts[len(answer_counts) // 2],
            answer_counts[-1],
        )
        first = tokenize_example(
            train_rows[0], tokenizer, system_prompt, max_seq_length, args.allow_truncation
        )
        if first:
            print("first question:", train_rows[0].get("instruction", "")[:100])
        return

    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU required. Enable a GPU runtime before training.")

    print("GPU:", torch.cuda.get_device_name(0))
    print("Compute capability:", torch.cuda.get_device_capability(0))

    compute_dtype = torch.float16
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=compute_dtype,
        bnb_4bit_use_double_quant=True,
    )

    print("Loading 4-bit model...")
    model = AutoModelForCausalLM.from_pretrained(
        config["model_name"],
        quantization_config=bnb_config,
        torch_dtype=compute_dtype,
        device_map="auto",
    )
    model.config.use_cache = False
    model.config.pad_token_id = tokenizer.pad_token_id

    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model.config.use_cache = False

    peft_config = LoraConfig(
        r=int(config.get("lora_r", 32)),
        lora_alpha=int(config.get("lora_alpha", 64)),
        lora_dropout=float(config.get("lora_dropout", 0.05)),
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=config.get("lora_target_modules", "all-linear"),
    )
    model = get_peft_model(model, peft_config)
    model.print_trainable_parameters()

    print("Tokenizing datasets...")
    train_dataset = build_dataset(
        train_rows, tokenizer, system_prompt, max_seq_length, args.allow_truncation
    )
    valid_dataset = build_dataset(
        valid_rows, tokenizer, system_prompt, max_seq_length, args.allow_truncation
    )
    print(f"Tokenized: train={len(train_dataset)} valid={len(valid_dataset)}")

    output_dir = Path(config["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)

    training_args = TrainingArguments(
        output_dir=str(output_dir),
        learning_rate=float(config.get("learning_rate", 1e-4)),
        num_train_epochs=float(config.get("num_train_epochs", 2)),
        per_device_train_batch_size=int(config.get("per_device_train_batch_size", 1)),
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=int(config.get("gradient_accumulation_steps", 16)),
        warmup_ratio=float(config.get("warmup_ratio", 0.03)),
        lr_scheduler_type=config.get("lr_scheduler_type", "cosine"),
        weight_decay=float(config.get("weight_decay", 0.0)),
        logging_steps=int(config.get("logging_steps", 10)),
        eval_strategy="steps",
        eval_steps=int(config.get("eval_steps", 100)),
        save_strategy="steps",
        save_steps=int(config.get("save_steps", 100)),
        save_total_limit=2,
        report_to="none",
        fp16=True,
        bf16=False,
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        optim="paged_adamw_8bit",
        remove_unused_columns=False,
        prediction_loss_only=True,
        dataloader_pin_memory=True,
        seed=int(config.get("seed", 42)),
        max_steps=args.max_steps,
    )

    collator = DataCollatorForSeq2Seq(
        tokenizer=tokenizer,
        padding=True,
        label_pad_token_id=-100,
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=valid_dataset,
        data_collator=collator,
    )

    print("Starting QLoRA training...")
    trainer.train()

    print("Saving adapter...")
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))
    print("Saved to", output_dir)


if __name__ == "__main__":
    main()
