# Milestone 1: skeleton and script (steps 0 to 5)

Goal and acceptance (SPEC 10): three real papers (Chinchilla, BatchNorm, a third one from the owner) produce scripts that the owner reads and rates **before** any audio is made.

Plan approved by the owner on 2026-12-13. One commit per step; never push without asking (nothing has been pushed yet).

## Next session: start here

State at the end of session 2026-12-14/15 (all committed, last commit `29aebaf` plus this handover; 138 tests pass; nothing pushed):

**Where Chinchilla stands.** `20261213-chinchilla-6d62` is `finished` through step 5. Its `review.md` holds the current best script: brief 2.1, plan 2.1, dialogue v2, editor v1 (two passes), fact check v2 (5 corrections applied and marked *corrected*). 2,188 words, about 14.6 minutes. Earlier versions in the episode folder: `compare_v1/`, `compare_v2/` (dialogue v1), `compare_fc_v1/` (the fact check v1 result).

**What happened this session** (details and evidence in `docs/llm-notes.md`, newest entries first):
1. Rerun from step 1 with brief 2.1, plan 2.1, dialogue v2: clean by the code checks, but 82 % of the length, repetitive across segments, partly a quiz.
2. Built 1.10, the editor in two passes (notes on the whole draft, then a rewrite per segment), on the owner's request for the best results rather than a list of edits. On Chinchilla: 97 % of the length, the why explained, the prediction lands; but the rewrite introduced overclaims.
3. Fact check v1 found nothing; v2 (structured audit of every claim, coverage checked in code) found 5 valid problems on the same script.
4. Bug fixed: the client retried read timeouts, so the long fact check was sent and billed several times; now no retry after a timeout, and `timeout_s` is 1,200.

**Next, in this order:**
1. **The owner reads and rates** `data/episodes/20261213-chinchilla-6d62/review.md` (the script, the fact-check report, the editor's notes). The owner's notes on tone, hosts and depth go into the editor prompt before any further tuning.
2. **Rerun steps 4 and 5 with editor v1.1** (built, not run; waiting for the owner's OK). First copy the current `04_notes.json`, `04_segments/`, `04_edited.json`, `05_factcheck.json`, `05_script.json` and `review.md` to `compare_v3/` in the episode folder. Then, from the repo root:
   `.venv/bin/python -u -m andsoforth resume 20261213-chinchilla-6d62 --from-step 4`
   Expected about 10 calls, about 460,000 tokens in (about 280,000 cached) and 170,000 out, about 30 minutes. Compare with `compare_v3/`: does the one thing to remember appear only in its four places, does the worked example hold against every option (start near the optimum, not one token per parameter), is the analogy's break still there after the fact check, are S2/S3/S6 free of question runs (code check `question_run`), any new overclaims?
3. **Then 1.11 and 1.12:** reading questions for the script in `review.md`; real runs on BatchNorm and the owner's paper (create with `.venv/bin/python -u -m andsoforth run <pdf>`; all steps 0 to 5 cost roughly 20 calls, about 850,000 tokens in, half of it cached, and 270,000 out, plus OCR).

**Open questions for the owner** (see also "Waiting for the owner" below): the config proposals in `config/README.md`, pinning a dated Mistral Large model ID.

**Known weak spots to watch:** the plan still ignores "about three numbers per segment" (S5 has 20 in its key points); the dialogue step writes short (82 %), which the editor now makes up; humour is thin for banter `playful`; the fact check's corrections can damage a planned moment (they patch one turn), so moments must be right in the editor.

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
| 1.7 | Steps 1 and 2: brief and plan (prompts, schemas, sign-off rule) | done (`79f28ef`, `6d8b1ea`); v2 after a critical review of the first real run (`82756ca`), v2.1 (`9209142`, run on Chinchilla 2026-12-14) |
| 1.8 | Step 3: dialogue per segment, word budget 70 to 130 %, one retry | done (`0209ef1`); v1 on Chinchilla: correct and on length, but a recital; v2 (`4bb35b7`) on Chinchilla 2026-12-14: clean by the code checks, but short and repetitive across segments |
| 1.9 | Code checks (SPEC 5), plus em dashes | done (`678b85c`, `48bb7ce`, `4bb35b7`): `pipeline/checks.py`, shown in `review.md`; thresholds to be tuned on real scripts |
| 1.10 | Steps 4 and 5: editor (notes, then rewrite per segment), fact check with corrections; repeated-fact checks | done (`11af0f2`); on Chinchilla 2026-12-14: editor good, fact check v1 missed three known errors |
| 1.11 | `review.md` per episode with listening/reading questions | brief, plan, script, fact-check report, editor's notes and draft done; questions for the script open |
| 1.12 | Real runs: Chinchilla, BatchNorm, third paper; report tokens and OCR pages | open (Chinchilla through step 3 once) |

## Prompt versions

| Prompt | Version | Run on real data? |
|---|---|---|
| `metadata.md` | 1 | yes (Chinchilla) |
| `brief.md` | 2.1 | v1, v2 and 2.1 on Chinchilla |
| `plan.md` | 2.1 | v1, v2 and 2.1 on Chinchilla |
| `dialogue.md` | 2 | v1 and v2 on Chinchilla |
| `editor.md` | 1.1 | v1 on Chinchilla; 1.1 not yet |
| `factcheck.md` | 2 | v1 on Chinchilla (missed known errors); v2 on Chinchilla (5 valid findings) |

Each prompt's header lists what changed and why; the evidence is in `docs/llm-notes.md`.

## Episodes

- `20261213-chinchilla-6d62` (`data/inbox/ml/chinchilla.pdf`): status `finished` (through step 5). Files: brief 2.1, plan 2.1, dialogue v2 (`03_dialogue.json`, segments in `03_segments/`), editor notes and rewrite (`04_notes.json`, `04_segments/`, `04_edited.json`), fact check (`05_factcheck.json`, `05_script.json`), `review.md` with script checks, plan checks, questions, script, plan and brief. Earlier versions in the episode folder: `compare_v1/` (brief and plan v1), `compare_v2/` (brief v2, plan v2, dialogue v1 and their `review.md`).
- Not created yet: BatchNorm (`data/inbox/ml/batchnorm.pdf`) and the owner's paper (`data/inbox/ml/Solar RRL - 2022 - Kunze - Contactless Inline IV Measurement of Solar Cells Using an Empirical Model-1.pdf`, 10 pages, two columns, no appendix, channel `ml`: the core is a CNN). Create with `.venv/bin/python -m andsoforth run <pdf> --to-step 2` (or further).

## 1.10 as built (owner's decision 2026-12-14)

After the dialogue v2 run the plan was a list of edits; on the owner's request for the best results it became a rewrite, because an edit list can cut but not add, and the draft lacks substance as well as having too much repetition (details in SPEC 4, step 4).

- **Checks (code only):** the plan check flags a fact in two body segments (was three); a new script check `repeated_fact` flags the same fact ID in two or more body segments. On the Chinchilla draft it finds exactly the known repetitions (Kaplan's schedule F4/F9/F29 in S2 and S4, the main rule F5 in four segments).
- **Step 4, pass 1 (notes, temperature 0.4):** one call; per segment cut, add, restyle, keep and `keep`/`rewrite`. `04_notes.json`.
- **Step 4, pass 2 (rewrite, temperature 0.6):** one call per segment, 90 to 115 % of the budget, one length retry; `keep` copies the draft if it fits. `04_segments/`, `04_edited.json`. Both passes share one prompt (`editor.md`) whose long context comes first, so the cache covers it (about 38,000 tokens on Chinchilla).
- **Step 5 (temperature 0):** findings with the corrected text of the whole turn, applied in code. `05_factcheck.json`, `05_script.json`. Targets in `factcheck.md` include the v2 cases ("that is the old mistake", "strictly proportional", the mini example that ignores the all-data option).
- **`review.md`:** fact-check report before the final script; editor's notes and the folded draft after it; script checks run on the furthest script.
- **Not in 1.10:** a dialogue v3 for the length shortfall. If the editor cannot bring the script to length, raise the writer's target or the 70 % retry threshold afterwards.
- **Shared code:** step 3's prompt context and its segment call with the length retry are now helpers in `pipeline/dialogue.py`, used by the editor.

## Decided on 2026-12-26

- **Config proposals approved** (banned phrases, Nora's pet phrase, inferred card fields, arc shares of `briefing`, `deep_dive`, `debate`); recorded in `config/README.md`. The non-standard arc shares may still change after the first listening test.
- **OK for the rerun of steps 4 and 5 with editor v1.1.**

## Waiting for the owner

- Reading and rating the Chinchilla script (`review.md`).
- Pin a dated Mistral Large model ID? The API only reports `mistral-large-latest` (see `docs/llm-notes.md`).
- Optional: read `data/episodes/20261213-chinchilla-6d62/review.md`.

## Open design points

- **Numbers by ear:** the plan prompt's "about three numbers per segment" is still ignored in plan 2.1 (S5: 20 numbers in its key points, S6: 11). Dialogue v2 no longer piles them into single turns (3 findings, was 22), but S5 still has 21 numbers in 387 words, asked for one by one. If the editor cannot thin them out, give the plan a separate field for the numbers the listener hears.
- **Length shortfall:** dialogue v2 writes 72 to 96 % of each segment's budget (82 % overall), all above the 70 % retry threshold. See "Proposed plan for 1.10".
- **Reasoning tokens are the cost driver:** 81,249 of 87,190 output tokens of the dialogue run. Check whether Mistral offers a way to limit reasoning for Large, or whether a non-reasoning model is good enough for some steps.
- **Several sources per episode:** every brief numbers its facts F1, F2, ..., so IDs collide across sources. Needs source-prefixed IDs (for example `S2F14`) before an episode with two papers is planned. Milestone 1 uses one paper per episode.
- **Check thresholds** (`pipeline/checks.py`: talk share, numbers per turn and per hundred words) are first guesses; tune them on real scripts.

## Spend so far

Session 2026-12-13:

| What | Amount |
|---|---|
| LLM calls | 16 in total: 435,023 tokens in (276,368 of them cached) and 167,286 out |
| of which | schema probe 488 in / 1,697 out; Chinchilla metadata 2 × 2,529 in / 1,794 and 2,746 out; brief v1 31,732 / 24,025; plan v1 13,032 / 12,150; brief v2 32,042 / 14,536; plan v2 11,608 / 17,547 (rejected: five light moments) and 16,570 / 5,601; dialogue v1 8 calls 324,493 / 87,190 (81,249 reasoning) |
| OCR pages | 36 (Chinchilla, about $0.14) |
| TTS characters | 0 |
| Episodes | 0 complete |

Session 2026-12-14:

| What | Amount |
|---|---|
| LLM calls | 19: 779,913 tokens in (472,576 cached) and 240,660 out (213,781 reasoning) |
| of which | Chinchilla brief 2.1 32,100 / 12,145; plan 2.1 11,953 / 13,308; dialogue v2 7 calls 273,833 / 72,335; editor notes 42,664 / 15,519; rewrite 8 calls 382,066 / 95,566; fact check 37,297 / 31,787 |
| OCR pages, TTS characters | 0, 0 |
| Scripts complete (step 5) | 1 (Chinchilla) |

Session 2026-12-15:

| What | Amount |
|---|---|
| LLM calls | fact check v2: 38,592 in (38,400 cached) / 62,379 out (51,215 reasoning); plus two or three stopped attempts of the same call, not logged (timeout bug) |

## Environment notes

Since 2026-12-26 the work happens on the owner's **Linux Mint 22.3** laptop (Ubuntu noble base). Sessions up to 2026-12-15 ran on Windows; the older commands in `docs/llm-notes.md` and in this file's history show `.venv\Scripts\python.exe` and `wsl docker ...`.

- Python 3.12 venv in `.venv/`: `.venv/bin/python`. The system `python3` is also 3.12 but has none of the dependencies.
- Docker Engine and compose from apt (`docker.io`, `docker-compose-v2`): `docker compose up -d db`; container `andsoforth-db-1`, volume `andsoforth_db-data`, test database `andsoforth_test`.
- Tests: `.venv/bin/python -m pytest backend -q` (needs the database running; tests never call the API).
- `review.md` can be rebuilt at any time without cost: `.venv/bin/python -m andsoforth review <id>`.
- Prompts are loaded once per process, so a running episode keeps one prompt version even if the file changes meanwhile.
- Run paid steps with `python -u` and redirect to a log, so progress is visible; long calls (fact check about 8 minutes) are normal.
- **The Windows machine still holds the only copy of the first Chinchilla episode** (`data/episodes/20261213-chinchilla-6d62/`, including `review.md` and the `compare_*` folders) and its Postgres rows. `data/` is not in Git. The owner decided on 2026-12-26 to rebuild steps 0 to 3 on Linux rather than copy it across, so the script he rates is a fresh run.
