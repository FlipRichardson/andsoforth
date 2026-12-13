# Milestone 1: skeleton and script (steps 0 to 5)

Goal and acceptance (SPEC 10): three real papers (Chinchilla, BatchNorm, a third one from the owner) produce scripts that the owner reads and rates **before** any audio is made.

Plan approved by the owner on 2026-12-13. One commit per step; never push without asking.

## Steps

| Step | Content | Status |
|---|---|---|
| 1.0 | Initial commit of spec, renderer, docs | done (`bba66fb`) |
| 1.1 | Skeleton: `backend/` package, settings, `doctor`, db-only `docker-compose.yml`, `.gitattributes` | done (`25d01f6`) |
| 1.2 | Database: models, Alembic `0001`, `migrate`, constraint tests | done (`92ffc82`) |
| 1.3 | Configuration: show, cast, profiles, pipeline, channels, validation | done (`9af6ef8`) |
| 1.4 | Mistral client, structured output, call log, fake client | done (`4a7f68f`, `711bb07`) |
| 1.5 | Runner (resume, `--from-step`, `--to-step`), `run`/`resume`/`status`, migration `0002` | done (`686611e`); PDF only (`73fef6b`) |
| 1.6 | Step 0: OCR, split into main text/appendix/references, metadata via LLM; prompt loader | done (`f76ab9e`); real run on Chinchilla OK after a DOI fix |
| 1.7 | Steps 1 and 2: brief and plan (prompts, schemas, sign-off rule) | done (`79f28ef`, `6d8b1ea`); v2 after the critical review of the first real run: prompts, segment rules, `review.md` checks |
| 1.8 | Step 3: dialogue per segment, word budget 70 to 130 %, one retry | done (`0209ef1`); first real run on Chinchilla: correct and on length, but a recital; prompt v2 written, not run yet |
| 1.9 | Code checks (SPEC 5), plus em dashes | done: `pipeline/checks.py`, shown in `review.md`; thresholds to be tuned on real scripts |
| 1.10 | Steps 4 and 5: editor, fact check with corrections | open |
| 1.11 | `review.md` per episode with listening/reading questions | brief and plan done (v2: checks, quoted questions, fact texts beside the plan); script part open |
| 1.12 | Real runs: Chinchilla, BatchNorm, third paper; report tokens and OCR pages | open |

## Waiting for the owner

- Third paper: chosen (the owner's Solar RRL paper on contactless IV measurement, channel `ml`, in `data/inbox/ml/`). Not run yet.
- Review of config proposals (see `config/README.md`, section "Waiting for the owner's review").
- Channel for the third paper if it is not about machine learning.
- Pin a dated Mistral Large model ID? The API only reports `mistral-large-latest` (see `docs/llm-notes.md`).

## Open design points

- Step 5 (fact check) must check what no prompt rule held in the v2 run: arithmetic the plan or dialogue invents (mini example), exceptions to summary claims ("won on everything"), and term explanations against the paper (MMLU: 57 tasks, not questions). See `docs/llm-notes.md`.
- Numbers per segment: the prompt rule was ignored in the key idea (14 and 15 numerals). Decide between a hard rule in code and a field for the numbers the listener hears.

- Several sources per episode: every brief numbers its facts F1, F2, ..., so IDs collide across sources. Needs source-prefixed IDs (for example `S2F14`) before an episode with two papers is planned. Milestone 1 uses one paper per episode.

## Spend so far (session 2026-12-13)

| What | Amount |
|---|---|
| LLM calls | 16 in total, 435,023 tokens in (276,368 of them cached) and 167,286 out. Chinchilla dialogue v1: 8 calls, 324,493 in / 87,190 out (81,249 reasoning). Before that 8 calls: (schema probe 488 in / 1,697 out; Chinchilla metadata 2 × 2,529 in / 1,794 and 2,746 out; Chinchilla brief v1 31,732 in / 24,025 out; plan v1 13,032 in / 12,150 out; brief v2 32,042 in / 14,536 out; plan v2 11,608 in / 17,547 out (rejected) and 16,570 in / 5,601 out) |
| OCR pages | 36 (Chinchilla, about $0.14) |
| TTS characters | 0 |
| Episodes | 0 |

## Environment notes

- Python 3.12 venv in `.venv/`; `py` starts 3.13, so do not use it.
- Docker Engine in WSL Ubuntu; container `andsoforth-db-1`, volume `andsoforth_db-data`, test database `andsoforth_test`.
- Dev database is at migration `0002`.
- Episode `20261213-chinchilla-6d62` is done through step 2 (status `stopped`); its `review.md` shows plan v2 and brief v2; the v1 outputs are kept in `compare_v1/` in the episode folder. Prompts are now at v2.1 (not yet run). Waiting for the owner's verdict on the plan before step 3 is built against it.
