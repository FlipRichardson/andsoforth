# Milestone 1: skeleton and script (steps 0 to 5)

Goal and acceptance (SPEC 10): three real papers (Chinchilla, BatchNorm, a third one from the owner) produce scripts that the owner reads and rates **before** any audio is made.

Plan approved by the owner on 2026-12-13. One commit per step; never push without asking (nothing has been pushed yet).

## Next session: start here

State after the owner's segment-by-segment review of 2026-12-27 and four rounds
of the cheap iteration loop. 161 tests pass. Nothing has been pushed; about 25
commits sit on `main` waiting for the owner's go-ahead.

**What changed since the review.** The owner read the first complete script
segment by segment and the findings became binding decisions, written up in
`docs/owner-review-20261227.md` and folded into `SPEC.md` section 4. The short
version: the core explanation outranks coverage, depth means resolving a
tension rather than adding facts, the key idea runs in three layers (build,
stress, land), and two of the rules that had made explanation impossible were
our own -- a 35-word turn cap with no listening-test evidence and a check that
forbade any two consecutive turns by one host.

**The loop he asked for is running.** `resume <id> --from-step 2 --to-step 3
--max-segments 5` rewrites the plan and the first five segments only -- the
cold open, the problem and all three key-idea layers -- for about one fifth of
a full run. Steps 0 and 1 are never repeated. Each round is kept in
`data/baselines/r<n>-chinchilla/` so two drafts can be read side by side. The
round-by-round account is `docs/iteration-log.md`; the summary is that round 1
got the derivation into the script for the first time, round 2 fixed the form
and lost the substance, and round 3 produced the best draft so far.

**Read `data/baselines/r3-chinchilla/review.md`, the key-idea segments.** The
worked example now runs five turns with the hosts alternating: the premise is
spoken out loud, three splits of the same budget are compared, and the balanced
one wins by about five times. The arithmetic is correct and a listener can
follow it by ear. This is the thing that was broken in the first script and in
round 2, and it is the single most useful thing to judge.

**One change needs the owner's eye, because it reshapes every episode.** The
standard profile's arc share for the key idea went from 35 % to 45 %, taken
from `problem`, `does_it_work` and `so_what`. At 35 % split over three layers
the build layer came out at 18 % of the episode, which is less than the single
key-idea segment got in the first script he already judged too fast. His review
licenses the trade ("if one result is missing or too fast we would rather
accept this"), but it is his call: the note and the revert instruction are in
`config/profiles.yaml`.

**Still open, in this order:**
1. **Phase 4, the editor and the fact check.** Untouched by the loop so far,
   because the loop stops at step 3. The editor invents causes (two runs in a
   row), compressed the worked example's premise away, and cut the mechanism to
   feed the recap. The fact check then read the bare numbers as claims about
   the paper and substituted the paper's fitted loss, which is arithmetically
   right and useless by ear. It needs a verdict for "toy example, premise
   missing" that asks for the premise instead of replacing it, and corrections
   landing inside a planned moment should be reported rather than applied
   silently.
2. **One full run through step 5** for the owner to rate, once the loop stops
   finding things in step 3.
3. **1.12: the other two papers.** `batchnorm.pdf` and `attention.pdf` are in
   `data/inbox/ml/`, and the owner has said he knows the Attention paper and
   remembers it explaining poorly, which makes it the interesting test. Three
   rounds deep on Chinchilla is already close to tuning *to* one paper rather
   than testing *with* it.
4. **Decide which Solar RRL PDF to use.** The two files in `data/inbox/ml/`
   differ by checksum despite both being 3.2 MB. Unless the owner says
   otherwise, the `-1` will be used.

The owner judges content and sound. Before each paid run: ask, state the
expected cost, and report the actual tokens afterwards.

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
| 1.11 | `review.md` per episode with listening/reading questions | done (`ff6f68c`): brief, plan, script, fact-check report, editor's notes and draft, plus "Questions on the script" quoting the one thing's restatements, the cold open, the greeting, each host's longest turn and the sign-off |
| 1.12 | Real runs: Chinchilla, BatchNorm, third paper; report tokens and OCR pages | Chinchilla done twice through step 5 (2026-12-14 on Windows, 2026-12-27 on Linux); `status <id>` reports tokens per step and OCR pages (`59ba511`); BatchNorm and the solar-cell paper open |

## Prompt versions

| Prompt | Version | Run on real data? |
|---|---|---|
| `metadata.md` | 1 | yes (Chinchilla) |
| `brief.md` | 2.1 | v1, v2 and 2.1 on Chinchilla |
| `plan.md` | 2.2 | v1, v2 and 2.1 on Chinchilla; 2.2 (one thing: 25 words, no dashes) not yet |
| `dialogue.md` | 2 | v1 and v2 on Chinchilla |
| `editor.md` | 1.1 | v1 and 1.1 on Chinchilla (1.1 on 2026-12-27: 99 % of length, no retry, first `keep`) |
| `factcheck.md` | 2 | v1 on Chinchilla (missed known errors); v2 twice (5 findings on 2026-12-14, 7 on 2026-12-27) |

Each prompt's header lists what changed and why; the evidence is in `docs/llm-notes.md`.

## Episodes

- `20261227-chinchilla-12ce` (Linux, 2026-12-27): status `finished` through step 5. **The current script, and the one waiting to be rated.** Plan 2.1 (nine segments), dialogue 2, editor 1.1, fact check 2 with 7 findings applied. 2,224 words, about 14.8 minutes.
- `20261213-chinchilla-6d62` (Windows, 2026-12-13 to 15): finished through step 5, with `compare_v1/`, `compare_v2/` and `compare_fc_v1/`. **Only on the Windows machine**; its findings live in `docs/llm-notes.md`.
- Not created yet: BatchNorm (`data/inbox/ml/batchnorm.pdf`, 11 pages) and the owner's paper (`data/inbox/ml/Solar RRL - 2022 - Kunze - Contactless Inline IV Measurement of Solar Cells Using an Empirical Model.pdf`, 10 pages, two columns, no appendix, channel `ml`: the core is a CNN). Create with `.venv/bin/python -u -m andsoforth run <pdf>`.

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

- **Numbers by ear: now decided by evidence, needs building.** The prose rule "about three numbers per segment" has been ignored in every plan run (2026-12-14: S5 had 20; 2026-12-27: S2 has 13, S6 has 12), and the editor does **not** thin them out either (S4: 16 numbers in 272 words after the rewrite). The condition in the old wording ("if the editor cannot thin them out") is answered. Give the plan a separate field for the numbers the listener hears and check it in code.
- **The editor invents causes.** Two runs, two invented reasons ("because each one matches the learning-rate cycle", "to be conservative"). It fills a missing *why* by making one up. Needs its own rule in `editor.md`.
- **A worked example loses its premise.** The plan's toy loss function was compressed away by the editor, so the fact check read the numbers as claims about the paper and "corrected" them into nonsense (2026-12-27). Two fixes: the editor keeps a premise in the script, and the fact check gets a verdict for "premise missing" that asks for it instead of substituting the paper's numbers.
- **Proposed mechanism for both number problems (one change, not two): the plan says where every spoken number comes from.** One field per segment for the numbers the listener hears, capped and checked in code, and a mark on the ones that are **invented illustration** rather than the paper's. The mark is what actually fixes the mini example: today the fact check has no way to tell a toy premise from a claim about the paper, so it guessed, and substituting the paper's fitted loss was the only move open to it. Told which numbers are illustrative, it checks them for internal consistency instead. Needs the owner's view on how much invention a toy example may contain.
- **Reframe on the editor inventing causes: fix the correction, not only the editor.** A rewriting model inventing a plausible cause is expected behaviour, and the design already says so ("a rewrite introduces new errors, as expected; the fact check must catch them") — and the fact check *did* catch both instances. What is actually broken is the correction step: it rewrites one turn while blind to the moment that turn belongs to, which is how it broke the mini example. A correction that lands inside a planned moment should be reported for a decision instead of applied silently. The editor rule about causes is worth adding as a second line, not as the fix.
- **`repeated_fact` counts one moment as a repetition.** The mini example's turns all carry the same fact IDs, which the check reports as a repetition across segments. Exclude consecutive turns of one moment, or count segments rather than turn groups.
- **Reasoning tokens are the cost driver, confirmed:** 88 % of all output tokens (275,335 of 312,289), worst in the plan step. Whether reasoning can be limited for the simple calls (metadata) is still open.
- **Cache warm-up:** steps that make a single call (metadata, brief, plan, editor notes, fact check) get zero cache hits; only the segment loops benefit (76 % on dialogue, 74 % on the rewrites).
- **Several sources per episode:** fact IDs still collide across sources (needs `S2F14`-style prefixes). Milestone 1 uses one paper per episode.
- **Check thresholds** (`pipeline/checks.py`): the talk-share margin now has real data against it (S2 and S6: a lead with 46 % and 44 %). Still first guesses; tune when more scripts exist.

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

Night of 2026-12-26/27 (Linux):

| What | Amount |
|---|---|
| LLM calls | 22: 880,240 tokens in (563,200 cached) and 312,289 out (275,335 reasoning), 36 min of call time |
| of which | metadata 2,529 / 1,985; brief 32,100 / 10,522; plan 11,056 / 18,446; dialogue 9 calls 357,017 / 87,617; editor notes 43,778 / 19,439; rewrite 8 calls 396,201 / 107,468; fact check 37,559 / 66,812 |
| OCR pages | 36 (Chinchilla, about $0.14) |
| TTS characters | 0 |
| Scripts complete (step 5) | 1 (Chinchilla, `20261227-chinchilla-12ce`) |
| Episodes against the session budget | 1 of 5 |

## Environment notes

Since 2026-12-26 the work happens on the owner's **Linux Mint 22.3** laptop (Ubuntu noble base). Sessions up to 2026-12-15 ran on Windows; the older commands in `docs/llm-notes.md` and in this file's history show `.venv\Scripts\python.exe` and `wsl docker ...`.

- Python 3.12 venv in `.venv/`: `.venv/bin/python`. The system `python3` is also 3.12 but has none of the dependencies.
- Docker Engine and compose from apt (`docker.io`, `docker-compose-v2`): `docker compose up -d db`; container `andsoforth-db-1`, volume `andsoforth_db-data`, test database `andsoforth_test`.
- Tests: `.venv/bin/python -m pytest backend -q` (needs the database running; tests never call the API).
- `review.md` can be rebuilt at any time without cost: `.venv/bin/python -m andsoforth review <id>`.
- Prompts are loaded once per process, so a running episode keeps one prompt version even if the file changes meanwhile.
- Run paid steps with `python -u` and redirect to a log, so progress is visible; long calls (fact check about 8 minutes) are normal.
- **The Windows machine still holds the only copy of the first Chinchilla episode** (`data/episodes/20261213-chinchilla-6d62/`, including `review.md` and the `compare_*` folders) and its Postgres rows. `data/` is not in Git. The owner decided on 2026-12-26 to rebuild steps 0 to 3 on Linux rather than copy it across, so the script he rates is a fresh run.
