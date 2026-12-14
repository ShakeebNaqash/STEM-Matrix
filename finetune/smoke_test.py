"""One-step QLoRA check for Colab.

Loads the configured model, trains one step on 8 ChatML prompt and completion
examples, and prints the label mask for the first example. The completion is
the answer plus the ChatML end token. TRL 0.17.0 is the first release whose
SFTConfig has completion_only_loss. TRL 0.16.1 does not have that field.

    python finetune/smoke_test.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import torch
import yaml
from datasets import Dataset
from peft import LoraConfig
from peft import prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM
from transformers import AutoTokenizer
from transformers import BitsAndBytesConfig
from trl import SFTConfig
from trl import SFTTrainer

from prompts import prompt_from_row
from prompts import training_row

FINETUNE = Path(__file__).resolve().parent


def _examples() -> list[dict[str, str]]:
    rows = []
    for index in range(8):
        passage = {
            "chunk_id": f"c{index}",
            "book_id": "calc",
            "book": "Calculus Volume 1",
            "section": "2.2",
            "section_title": "The Limit of a Function",
            "text": "A limit describes the value a function approaches.",
        }
        answer = f"A limit describes the approached value in example {index} [1]."
        row = training_row(f"What does a limit describe in example {index}?", [passage], answer)
        rows.append(
            {
                "prompt": prompt_from_row(row),
                "completion": str(row["output"]) + "<|im_end|>\n",
            }
        )
    return rows


def _print_mask(tokenizer: object, example: dict[str, object]) -> None:
    ids = [int(token) for token in example["input_ids"]]
    mask = [int(flag) for flag in example["completion_mask"]]
    labels = [-100 if flag == 0 else token for token, flag in zip(ids, mask)]
    trained = [(token, label) for token, label in zip(ids, labels) if label != -100]
    convert = getattr(tokenizer, "convert_ids_to_tokens")
    decode = getattr(tokenizer, "decode")
    print("masked", labels.count(-100), "trained", len(trained))
    print("decoded_trained", repr(decode([token for token, _label in trained])))
    print("token_id\tlabel\ttoken")
    for token, label in trained:
        piece = convert([token])[0]
        print(f"{token}\t{label}\t{piece}")


def main() -> int:
    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU required. Run this on Colab with a GPU runtime.")
    config = yaml.safe_load((FINETUNE / "config.yaml").read_text(encoding="utf-8"))
    model_name = str(config["model_name"])
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    dataset = Dataset.from_list(_examples())
    compute_dtype = torch.float16
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=True,
        ),
        torch_dtype=compute_dtype,
        device_map="auto",
    )
    model.config.use_cache = False
    model.config.pad_token_id = tokenizer.pad_token_id
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model.config.use_cache = False
    args = SFTConfig(
        output_dir=str(FINETUNE / "outputs" / "smoke"),
        max_steps=1,
        per_device_train_batch_size=8,
        gradient_accumulation_steps=1,
        learning_rate=float(config["learning_rate"]),
        logging_steps=1,
        save_strategy="no",
        report_to="none",
        fp16=False,
        bf16=False,
        gradient_checkpointing=True,
        optim="paged_adamw_8bit",
        max_length=512,
        completion_only_loss=True,
        packing=False,
        seed=23,
    )
    trainer = SFTTrainer(
        model=model,
        args=args,
        train_dataset=dataset,
        peft_config=LoraConfig(
            r=8,
            lora_alpha=16,
            lora_dropout=0.05,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules="all-linear",
        ),
        processing_class=tokenizer,
    )
    trainer.train()
    prepared = trainer.train_dataset
    if prepared is None:
        raise SystemExit("SFTTrainer did not keep a training dataset.")
    _print_mask(tokenizer, prepared[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
