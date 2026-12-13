# LLM notes (Mistral, script steps 0 to 5)

Findings from real calls. Newest first.

## 2026-12-13: step 0 on Chinchilla (OCR 36 pages, 2 metadata calls)

- **OCR** (`mistral-ocr-latest`, 6.0 MB PDF, 36 pages billed): clean Markdown. Headings numbered ("3.2. Approach 2: IsoFLOP profiles"), 286 table rows as Markdown tables, formulas as LaTeX (inline `\( … \)`, display formulas on their own lines, no `$`), figures as `![img-0.jpeg](img-0.jpeg)` placeholders followed by their caption. Small noise on page 1 (the logo letter "D"). No "Abstract" heading.
- **Split:** all 20 main-text headings in main, `References` correct, `Appendix` and A to J in the appendix. Main 48,651 characters, appendix 34,489, references 17,241.
- **Bug found and fixed:** the regex fallback took a DOI from the reference list as the paper's DOI. Now only the arXiv stamp on page 1 is filled in by regex; any other identifier must appear on the first pages.
- **Reasoning tokens confirmed:** Mistral Large returns a `thinking` content chunk and reports `completion_tokens_details.reasoning_tokens` (1,563 and 2,515 of 1,794 and 2,746 completion tokens). They are billed as output. Same prompt, temperature 0, very different reasoning length.
- **Prompt caching** happens automatically: the second identical call had `cached_tokens: 2048`.

## 2026-12-13: schema probe (one call)

- **Strict `json_schema` accepts Pydantic's schema** including `$defs`/`$ref`, `Literal`, optional fields, defaults, `pattern`, `ge`/`le` and list length limits. Valid on the first attempt.
- **Model name:** the API answers with `mistral-large-latest`, not a dated version. The log therefore cannot tell which Large version wrote an episode; if that matters, pin a dated model ID in `config/pipeline.yaml`.
- **Token count looks too high:** 488 prompt tokens, 1,697 completion tokens for a 953-character answer (about 250 tokens). Probably hidden reasoning tokens counted as completion. The log now keeps Mistral's full `usage` (`usage_raw`) and any non-text content chunks (`other_content`); check them on the first real run, since completion tokens drive the cost.
- **Duration:** 14 s for this small call. Long steps (dialogue per segment) will take minutes.
- **Style:** the model wrote an em dash ("Right—equal scaling"). Not covered by the current code checks; step 6 must handle dashes for Voxtral.
