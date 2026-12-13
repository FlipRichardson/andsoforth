# Milestone 1: skeleton and script (steps 0 to 5)

Goal and acceptance (SPEC 10): three real papers (Chinchilla, BatchNorm, a third one from the owner) produce scripts that the owner reads and rates **before** any audio is made.

Plan approved by the owner on 2026-12-13. One commit per step; never push without asking (nothing has been pushed yet).

## Next session: start here

State at the end of session 2026-12-13 (all committed, 123 tests pass):

1. **Waiting for the owner's OK:** rerun Chinchilla from step 2 with plan prompt v2.1 and dialogue prompt v2:
   `.\.venv\Scripts\python.exe -m andsoforth resume 20261213-chinchilla-6d62 --from-step 2 --to-step 3`
   Expected cost about one plan call plus eight dialogue calls: about 360,000 tokens in (mostly cached) and 100,000 to 110,000 out. Keep a copy of `02_plan.json`, `03_dialogue.json` and `review.md` first (for example in `compare_v2/` in the episode folder), then compare the new script with the first one (findings in `docs/llm-notes.md`, newest entry).
2. **Then 1.10:** editor (step 4) and fact check (step 5). Design notes are below.
3. **Then 1.11 and 1.12:** script questions in `review.md`; real runs on BatchNorm and the owner's paper. Steps 0 to 2 cost about 3 calls plus OCR per paper (Chinchilla: 36 pages; the owner's paper has 10).

The owner judges content. Before each paid run: ask, state the expected cost, and report the actual tokens afterwards.

## Steps

| Step | Content | Status |
|---|---|---|
| 1.0 | Initial commit of spec, renderer, docs | done (`bba66fb`) |
| 1.1 | Skeleton: `backend/` package, settings, `doctor`, db-only `docker-compose.yml`, `.gitattributes` | done (`25d01f6`) |
| 1.2 | Database: models, Alembic `0001`, `migrate`, constraint tests | done (`92ffc82`) |
| 1.3 | Configuration: show, cast, profiles, pipeline, channels, validation | done (`9af6ef8`) |
| 1.4 | Mistral client, structured output, call log, fake client | done (`4a7f68f`, `711bb07`) |
| 1.5 | Runner (resume, `--from-step`, `--to-step`), `run`/`resume`/`status`, migration `0002` | done (`686611e`); PDF only (`73fef6b`) |
| 1.6 | Step 0: OCR, split into main text/appendix/references, metadata via LLM; prompt loader | done (`f76ab9e`, `9753bbe`); real run on Chinchilla OK after a DOI fix |
| 1.7 | Steps 1 and 2: brief and plan (prompts, schemas, sign-off rule) | done (`79f28ef`, `6d8b1ea`); v2 after a critical review of the first real run (`82756ca`), v2.1 (`9209142`, not run yet) |
| 1.8 | Step 3: dialogue per segment, word budget 70 to 130 %, one retry | done (`0209ef1`); first real run on Chinchilla: correct and on length, but a recital; prompt v2 (`4bb35b7`, not run yet) |
| 1.9 | Code checks (SPEC 5), plus em dashes | done (`678b85c`, `48bb7ce`, `4bb35b7`): `pipeline/checks.py`, shown in `review.md`; thresholds to be tuned on real scripts |
| 1.10 | Steps 4 and 5: editor, fact check with corrections | open |
| 1.11 | `review.md` per episode with listening/reading questions | brief, plan and the script text done; questions for the script open |
| 1.12 | Real runs: Chinchilla, BatchNorm, third paper; report tokens and OCR pages | open (Chinchilla through step 3 once) |

## Prompt versions

| Prompt | Version | Run on real data? |
|---|---|---|
| `metadata.md` | 1 | yes (Chinchilla) |
| `brief.md` | 2.1 | v1 and v2 on Chinchilla; 2.1 not yet |
| `plan.md` | 2.1 | v1 and v2 on Chinchilla; 2.1 not yet |
| `dialogue.md` | 2 | v1 on Chinchilla; v2 not yet |

Each prompt's header lists what changed and why; the evidence is in `docs/llm-notes.md`.

## Episodes

- `20261213-chinchilla-6d62` (`data/inbox/ml/chinchilla.pdf`): status `stopped` after step 3. Files: brief v2, plan v2, dialogue v1 (`03_dialogue.json`, segments in `03_segments/`), `review.md` with script checks, plan checks, questions, script, plan and brief. The v1 brief and plan are kept in `compare_v1/` in the episode folder.
- Not created yet: BatchNorm (`data/inbox/ml/batchnorm.pdf`) and the owner's paper (`data/inbox/ml/Solar RRL - 2022 - Kunze - Contactless Inline IV Measurement of Solar Cells Using an Empirical Model-1.pdf`, 10 pages, two columns, no appendix, channel `ml`: the core is a CNN). Create with `.\.venv\Scripts\python.exe -m andsoforth run <pdf> --to-step 2` (or further).

## Design notes for 1.10 (editor and fact check)

- **Editor (step 4, temperature 0.4):** gets the whole script (turns addressed as `S3.4`), the plan and the code-check findings. Open choice: return the whole edited script, or a list of edits (replace, delete, insert, merge turns) applied in code. Edits keep untouched turns and their fact IDs exactly and cost less output; a full rewrite can smooth transitions better. Decide after seeing dialogue v2.
- **What the editor must fix** (from the first script): number overload, formulas read aloud, plan labels spoken, the same host twice in a row, repetition across segments, a host who only feeds questions, borrowed character habits, broken greeting, one-word starts ("Heh.", "Exactly.").
- **Fact check (step 5, temperature 0):** one call with paper, brief and the numbered script; result is a list (turn, claim, problem, correction), applied, report kept (SPEC 4). It must explicitly check what no prompt rule has held so far: arithmetic made up for examples, exceptions to summary claims ("won on everything"; the paper reports losses on 4 of 57 MMLU tasks), causes presented as the only cause ("it is the schedule, that's why"), claims not in the paper ("because GPT-3 did"), term explanations, the hosts claiming the paper's work ("our prediction"), and 67.5 % (abstract) against 67.6 % (Table 6).

## Waiting for the owner

- OK for the Chinchilla rerun from step 2 (see "Next session").
- Review of config proposals (see `config/README.md`, section "Waiting for the owner's review"): banned-phrase proposals, Nora's pet phrase, card fields inferred from SPEC, arc shares of `briefing`, `deep_dive` and `debate`.
- Pin a dated Mistral Large model ID? The API only reports `mistral-large-latest` (see `docs/llm-notes.md`).
- Optional: read `data/episodes/20261213-chinchilla-6d62/review.md`.

## Open design points

- **Numbers by ear:** the plan prompt's "about three numbers per segment" was ignored (key-idea key points with 14 and 15 numerals), and the dialogue then recited them. Dialogue v2 now says the key points are notes, not text, with at most two numbers per turn. If v2 still recites them, make it a hard rule in code or give the plan a separate field for the numbers the listener hears.
- **Reasoning tokens are the cost driver:** 81,249 of 87,190 output tokens of the dialogue run. Check whether Mistral offers a way to limit reasoning for Large, or whether a non-reasoning model is good enough for some steps.
- **Several sources per episode:** every brief numbers its facts F1, F2, ..., so IDs collide across sources. Needs source-prefixed IDs (for example `S2F14`) before an episode with two papers is planned. Milestone 1 uses one paper per episode.
- **Check thresholds** (`pipeline/checks.py`: talk share, numbers per turn and per hundred words) are first guesses; tune them on real scripts.

## Spend so far (session 2026-12-13)

| What | Amount |
|---|---|
| LLM calls | 16 in total: 435,023 tokens in (276,368 of them cached) and 167,286 out |
| of which | schema probe 488 in / 1,697 out; Chinchilla metadata 2 × 2,529 in / 1,794 and 2,746 out; brief v1 31,732 / 24,025; plan v1 13,032 / 12,150; brief v2 32,042 / 14,536; plan v2 11,608 / 17,547 (rejected: five light moments) and 16,570 / 5,601; dialogue v1 8 calls 324,493 / 87,190 (81,249 reasoning) |
| OCR pages | 36 (Chinchilla, about $0.14) |
| TTS characters | 0 |
| Episodes | 0 complete |

## Environment notes

- Python 3.12 venv in `.venv/`; `py` starts 3.13, so do not use it. Git Bash has no `python` on its PATH.
- Docker Engine in WSL Ubuntu: `wsl docker compose up -d db`; container `andsoforth-db-1`, volume `andsoforth_db-data`, test database `andsoforth_test`. Dev database is at migration `0002`.
- Tests: `.\.venv\Scripts\python.exe -m pytest backend -q` (needs the database running; tests never call the API).
- `review.md` can be rebuilt at any time without cost: `.\.venv\Scripts\python.exe -m andsoforth review <id>`.
- Prompts are loaded once per process, so a running episode keeps one prompt version even if the file changes meanwhile.
