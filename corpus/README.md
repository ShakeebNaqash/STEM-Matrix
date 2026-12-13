Section-aware chunks for the OpenStax books listed in `metadata/books.json`.

The ingest reads CNXML modules from the OpenStax GitHub bundles. Equations stay as LaTeX (`$...$` inline, `$$...$$` on their own line). It does not extract text from PDFs. A book is included when `enabled` is true and its `source` object names the git repository, the collection file, and the OpenStax slug.

From the repository root:

```bash
python -m corpus.ingest --book all --dry-run
python -m corpus.ingest --book all --out corpus/processed/chunks.jsonl
python -m corpus.ingest --book openstax-calculus-volume-1 --out corpus/processed/chunks.jsonl
```

`--book` takes one book id or `all`. `--dry-run` prints chunk counts, token lengths, the share of chunks with math, and the modules that were dropped. It writes nothing.

Downloaded sources go in `corpus/raw/`, which is gitignored. Do not commit PDFs or that directory. `corpus/processed/chunks.jsonl` is the output to keep.

Each record keeps the original fields (`chunk_id`, `book_id`, `title`, `short_title`, `subject`, `page`, `chunk_index`, `text`, `source_url`, `license`, `license_url`, `author`, `edition`) and adds `chapter_number`, `chapter_title`, `section_number`, `section_title`, `content_type`, `has_math`, `anchor_url`, `in_retrieval_index`, `split`, `part`, and `parent_section_id`. `page` is null because the CNXML modules do not carry printed page numbers. `chunk_id` is the first 16 hex characters of SHA-1 over `book_id|section_number|chunk_index`. `in_retrieval_index` is false for exercises and true for everything else. When a long example, theorem, or exercise is split, both parts share `parent_section_id` (`book_id|section_number`) and `part` is 0, 1, .... These books are CC BY-NC-SA 4.0.

Chunks follow section boundaries. Inside a section the unit is the source paragraph, not the sentence. A display equation stays with the paragraph before it and the paragraph after it. A subsection heading stays with the paragraph that follows it. Figure, table, and equation cross-references use the printed number (`Figure 16.6`, `Equation 16.13`, `Table 2.1`, `Section 16.1`). A numbered display equation ends with `\tag{N.M}` so the printed number is in the chunk that holds the formula. A link to another module keeps the link text only, so a title is not repeated as "Title on title". The figure's own caption stays on one line after that number. Glossary terms are one definition chunk each, prefixed with the section title. The size cap is about 900 tokens, counted as words and symbols. A chunk under 40 tokens is merged into the previous chunk in the same section, unless it is a definition or only a heading. A worked example or theorem that runs past the cap splits at `Solution` or between paragraphs, and never inside an equation.

`content_type` is `formula` only for a chunk that is mostly equations, or for a Key Equations table. Exercise chunks keep each problem with its solution, and the section instructions come before the problems.

To count leftover conversion bugs:

```bash
python -m corpus.scan_quality
```

Tests:

```bash
python -m pytest corpus/tests
```
