# LLM notes (Mistral, script steps 0 to 5)

Findings from real calls. Newest first.

## 2026-12-13: schema probe (one call)

- **Strict `json_schema` accepts Pydantic's schema** including `$defs`/`$ref`, `Literal`, optional fields, defaults, `pattern`, `ge`/`le` and list length limits. Valid on the first attempt.
- **Model name:** the API answers with `mistral-large-latest`, not a dated version. The log therefore cannot tell which Large version wrote an episode; if that matters, pin a dated model ID in `config/pipeline.yaml`.
- **Token count looks too high:** 488 prompt tokens, 1,697 completion tokens for a 953-character answer (about 250 tokens). Probably hidden reasoning tokens counted as completion. The log now keeps Mistral's full `usage` (`usage_raw`) and any non-text content chunks (`other_content`); check them on the first real run, since completion tokens drive the cost.
- **Duration:** 14 s for this small call. Long steps (dialogue per segment) will take minutes.
- **Style:** the model wrote an em dash ("Right—equal scaling"). Not covered by the current code checks; step 6 must handle dashes for Voxtral.
