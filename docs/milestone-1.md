# Milestone 1: skeleton and script (steps 0 to 5)

Goal and acceptance (SPEC 10): three real papers (Chinchilla, BatchNorm, a third one from the owner) produce scripts that the owner reads and rates **before** any audio is made.

Plan approved by the owner on 2026-12-13. One commit per step; never push without asking. The owner pushed through `2bfaa22` on 2026-12-27; 2 commits after it are unpushed (no git credentials in this environment, so pushing is his action).

## Next session: start here

State after the owner's segment-by-segment review of 2026-12-27, five rounds
of the cheap iteration loop on Chinchilla, and **one complete run through step
5 on the Attention paper**. 174 tests pass. 70 commits on `main`; the owner
pushed through `2bfaa22` himself, and **2 commits are unpushed** (there are no
git credentials in this environment, so pushing is his action).

**Where the work stands.** The owner read the first complete script segment by
segment and the findings became binding decisions, written up in
`docs/owner-review-20261227.md` and folded into `SPEC.md` section 4: the core
explanation outranks coverage, depth means resolving a tension rather than
adding facts, the key idea runs in three layers (build, stress, land), and two
of the rules that had made explanation impossible were our own. Five rounds of
the loop then rebuilt steps 2 and 3 around that, and the full Attention run
tested steps 4 and 5 against the result for the first time.

**The loop he asked for.** `resume <id> --from-step 2 --to-step 3
--max-segments 5` rewrites the plan and the first five segments only -- the
cold open, the problem and all three key-idea layers -- for about one fifth of
a full run. Steps 0 and 1 are never repeated. Rounds are kept in
`data/baselines/r<n>-chinchilla/`. The full round-by-round account, including
the Attention run and everything it exposed, is `docs/iteration-log.md`. Read
that file before changing any prompt: it records three rules that were written
into prompt files but never reached the model, and the listening-test evidence
behind the ones that must not be relaxed.

**Read this first: `data/episodes/20261227-attention-3df4/review.md`.** Nine
segments, 2,273 words, the first complete script since round 0 and the one
waiting to be rated. The key-idea build layer (S4) is the thing to judge: it
derives each component from a question instead of listing it, opens on the
search-engine analogy and breaks it two turns later, and works a toy through
scaled dot-product attention that a listener can follow by ear.

### What the Attention run settled, and what it opened

**Settled, and it was the last untested part of the pipeline.** The fact check
left the toy example alone instead of substituting the paper's own figures into
it -- the failure that destroyed round 0. Its verdict on the reused toy reads
"Premise stated in the script; example's own numbers, not the paper's". The
editor kept the premise and the arithmetic too. Phase 4 is confirmed on that
point.

**Opened, in the order worth fixing (details and line references in
`docs/iteration-log.md`):**

1. **The editor chops turns and nothing stops it.** It took S4 from 26 turns /
   633 words to 38 turns / 626 words: seven words cut, twelve turns added, mean
   turn length 24 down to 16, Theo given turns of three and four words. Across
   the episode `talk_share` now reports Nora 65 % / Theo 35 %, outside the
   50 +- 10 band for the first time. `dialogue.md` requires forty words for a
   turn carrying an argument; `editor.md` says nothing about turn length. Fix
   in both the prompt and `checks.py`, since the rule is broken by the step
   that has no rule.
2. **A list split between two speakers is still a list.** The editor did not
   cut the architecture recitation in S4; it converted it to Q&A recitation
   (S4.28 "Okay, the whole model around that, then." then a 31-word stack
   list, S4.30 "And the decoder?" then a 21-word list). Neither question is a
   question. The `question_run` check **does** catch this -- it fired at S4.30
   and S5.6 -- so the fix is not a new rule but a consumer for the one we have:
   the editor never sees the finding and has no rule against the pattern.
   Worth auditing which findings reach the editor at all.
3. **Unsupported absolutes.** Three of the fact check's four findings were a
   universal quantifier the paper does not support: "the model never reads in
   order", "in every one of those systems ... never instead of it", "every
   competitor ... on both language pairs". One prompt rule, in `dialogue.md`
   and `plan.md`.
4. **Two `unplanned_number` bugs and one noisy check.** It flags years, which
   `unspoken_baseline` already ignores; and the worked-example exemption does
   not follow the toy when the stress layer reuses it. Separately
   `repeated_fact` produced 14 findings, the largest of them the toy being
   taught then stressed as designed.

**One change still needs the owner's eye, because it reshapes every episode.**
The standard profile's arc share for the key idea went from 35 % to 45 %,
taken from `problem`, `does_it_work` and `so_what`. His review licenses the
trade ("if one result is missing or too fast we would rather accept this"),
but it is his call: the note and the revert instruction are in
`config/profiles.yaml`. Plan 2.10, written after the Attention plan came back
as a parts list, also wants his eye. Note that `episode.json` freezes the
resolved profile, so a config change never reaches an existing episode; do not
hand-edit it.

**Also open:**
- **1.12: BatchNorm.** `data/inbox/ml/batchnorm.pdf` is still unused. Five
  rounds on Chinchilla plus one paper is close to tuning *to* two papers.
- **Decide which Solar RRL PDF to use.** The two files in `data/inbox/ml/`
  differ by checksum despite both being 3.2 MB. Unless the owner says
  otherwise, the `-1` will be used.

**Two operational gotchas, both learned the hard way:**
- **Do not edit module-level code while a run is in flight.** Prompts are safe
  (`prompting._load` is `lru_cache`d, one read per process, so a mid-run prompt
  edit cannot produce a mixed-version script). Code is not: editing
  `checks.py` mid-run crashed the Attention run's `_write_review`, because
  `review.py` is imported lazily at the end and met the stale `checks` module
  from process start. Nothing paid was lost -- every step writes before the
  next begins -- and `python -m andsoforth review <id>` in a fresh process
  recovered it.
- **A background watcher must match what failure prints.** The watcher for
  this run grepped for `done|failed|interrupted` and a Python traceback
  matches none of them, so it waited on a line that would never come.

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
| `plan.md` | 2.10 | v1 to 2.1 on Chinchilla; 2.3 to 2.7 in loop rounds 1 to 5; 2.9 and 2.10 on Attention |
| `dialogue.md` | 3.5 | v1, v2 on Chinchilla; 3 to 3.3 in loop rounds 1 to 5; 3.5 on Attention |
| `editor.md` | 1.1 | 1.1 on Chinchilla and on Attention. **Unchanged through the whole loop** -- the loop stops at step 3, so every editor finding is from two runs only |
| `factcheck.md` | 2.1 | v2 twice on Chinchilla (5 findings, then 7); 2.1 on Attention (4 findings, all applied, toy left alone) |

Each prompt's header lists what changed and why; the evidence is in `docs/llm-notes.md`.

## Episodes

- `20261227-attention-3df4` (Linux, 2026-12-27): status `finished` through step 5. **The current script, and the one waiting to be rated.** Plan 2.10, dialogue 3.5, editor 1.1, factcheck 2.1 with 4 findings applied. Nine segments, 2,273 words. Key idea 45 % of the arc; build layer S4 at 54 % of the key idea.
- `20261227-chinchilla-12ce` (Linux, 2026-12-27): status `finished` through step 5. Round 0, superseded as the reference script. Plan 2.1 (nine segments), dialogue 2, editor 1.1, fact check 2 with 7 findings applied. 2,224 words, about 14.8 minutes.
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

- **Reading and rating a complete script.** Now `data/episodes/20261227-attention-3df4/review.md` (Attention, plan 2.10). This is milestone 1's acceptance criterion and nothing has been judged since round 0.
- Plan 2.10 and the 45 % key-idea arc share, both of which reshape every episode.
- Pin a dated Mistral Large model ID? The API only reports `mistral-large-latest` (see `docs/llm-notes.md`).
- Optional: read `data/episodes/20261213-chinchilla-6d62/review.md`.

## Open design points

- **RESOLVED 2026-12-27, built.** `spoken_numbers` per segment, capped and checked in code (`MAX_SPOKEN_NUMBERS = 3`, 7 where there is a worked example), with `unplanned_number` on the script. Two bugs remain, listed under "start here". Original entry: **Numbers by ear: now decided by evidence, needs building.** The prose rule "about three numbers per segment" has been ignored in every plan run (2026-12-14: S5 had 20; 2026-12-27: S2 has 13, S6 has 12), and the editor does **not** thin them out either (S4: 16 numbers in 272 words after the rewrite). The condition in the old wording ("if the editor cannot thin them out") is answered. Give the plan a separate field for the numbers the listener hears and check it in code.
- **The editor invents causes.** Two runs, two invented reasons ("because each one matches the learning-rate cycle", "to be conservative"). It fills a missing *why* by making one up. Needs its own rule in `editor.md`.
- **RESOLVED 2026-12-27, confirmed on the Attention run.** The editor kept the toy's premise and arithmetic, and factcheck 2.1 judged the reused toy "correct -- premise stated in the script; example's own numbers, not the paper's" instead of substituting the paper's figures. Original entry: **A worked example loses its premise.** The plan's toy loss function was compressed away by the editor, so the fact check read the numbers as claims about the paper and "corrected" them into nonsense (2026-12-27). Two fixes: the editor keeps a premise in the script, and the fact check gets a verdict for "premise missing" that asks for it instead of substituting the paper's numbers.
- **RESOLVED 2026-12-27, built as described.** The toy is marked by a `mini_example` moment, which both exempts it from the density checks and tells the fact check it is illustration. Note the field `mini_example` is empty on every segment -- only the moment is set -- so a future rule keyed on the field would silently never fire. Original entry: **Proposed mechanism for both number problems (one change, not two): the plan says where every spoken number comes from.** One field per segment for the numbers the listener hears, capped and checked in code, and a mark on the ones that are **invented illustration** rather than the paper's. The mark is what actually fixes the mini example: today the fact check has no way to tell a toy premise from a claim about the paper, so it guessed, and substituting the paper's fitted loss was the only move open to it. Told which numbers are illustrative, it checks them for internal consistency instead. Needs the owner's view on how much invention a toy example may contain.
- **Reframe on the editor inventing causes: fix the correction, not only the editor.** A rewriting model inventing a plausible cause is expected behaviour, and the design already says so ("a rewrite introduces new errors, as expected; the fact check must catch them") — and the fact check *did* catch both instances. What is actually broken is the correction step: it rewrites one turn while blind to the moment that turn belongs to, which is how it broke the mini example. A correction that lands inside a planned moment should be reported for a decision instead of applied silently. The editor rule about causes is worth adding as a second line, not as the fix.
- **`repeated_fact` counts one moment as a repetition, and it got worse.** The Attention run produced **14 findings**, the largest being the toy taught in the build layer and then stressed in S5 -- which is the design. The check's own message already says "unless this is the same idea taught in another register", so it reports what it knows may be correct, and the top of `review.md` is now a wall of text. Exclude consecutive turns of one moment, make it layer-aware, or cap the section.
- **Reasoning tokens are the cost driver, confirmed:** 88 % of all output tokens (275,335 of 312,289), worst in the plan step. Whether reasoning can be limited for the simple calls (metadata) is still open.
- **Cache warm-up:** steps that make a single call (metadata, brief, plan, editor notes, fact check) get zero cache hits; only the segment loops benefit (76 % on dialogue, 74 % on the rewrites).
- **Several sources per episode:** fact IDs still collide across sources (needs `S2F14`-style prefixes). Milestone 1 uses one paper per episode.
- **Check thresholds** (`pipeline/checks.py`): the talk-share margin has real data both ways now. Per segment a lead at 46 % and 44 % was fine (S2, S6, round 0); across the Attention episode Nora reached **65 %** because the editor chopped Theo into three- and four-word turns, which is a genuine failure the band caught. Keep the band; the fix belongs in the editor, not the threshold.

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

### Session 2026-12-27 (Linux, the iteration loop and the Attention run)

| What | Amount |
|---|---|
| Loop rounds 1 to 5 | `--from-step 2 --to-step 3 --max-segments 5` on Chinchilla, about one fifth of a full run each. Round 3 was billed three times over, because a validator rule rejected a correct plan twice before it was found to be wrong (see `docs/iteration-log.md`) |
| Attention plan reruns | 2.9, then 2.10 after the first came back as a parts list |
| Attention full run (`20261227-attention-3df4`) | 27 calls, 709,241 in (417,792 cached), 393,997 out (349,633 reasoning), 52 min of call time |
| of which | metadata 2,211 / 2,639; brief 13,119 / 17,072; plan 2 calls 23,830 / 60,147; dialogue 14 calls 366,547 / 143,797; editor notes 30,274 / 26,953; rewrite 7 calls 250,711 / 98,950; factcheck 22,549 / 44,439 |
| OCR pages | 15 (Attention) |
| TTS characters | 0 |
| Scripts complete (step 5) | 1 (Attention) |
| Cost of the full run | roughly $3, against the $2.60 estimated when it was approved |

## Environment notes

Since 2026-12-26 the work happens on the owner's **Linux Mint 22.3** laptop (Ubuntu noble base). Sessions up to 2026-12-15 ran on Windows; the older commands in `docs/llm-notes.md` and in this file's history show `.venv\Scripts\python.exe` and `wsl docker ...`.

- Python 3.12 venv in `.venv/`: `.venv/bin/python`. The system `python3` is also 3.12 but has none of the dependencies.
- Docker Engine and compose from apt (`docker.io`, `docker-compose-v2`): `docker compose up -d db`; container `andsoforth-db-1`, volume `andsoforth_db-data`, test database `andsoforth_test`.
- Tests: `.venv/bin/python -m pytest backend -q` (needs the database running; tests never call the API).
- `review.md` can be rebuilt at any time without cost: `.venv/bin/python -m andsoforth review <id>`.
- Prompts are loaded once per process, so a running episode keeps one prompt version even if the file changes meanwhile.
- Run paid steps with `python -u` and redirect to a log, so progress is visible; long calls (fact check about 8 minutes) are normal.
- **The Windows machine still holds the only copy of the first Chinchilla episode** (`data/episodes/20261213-chinchilla-6d62/`, including `review.md` and the `compare_*` folders) and its Postgres rows. `data/` is not in Git. The owner decided on 2026-12-26 to rebuild steps 0 to 3 on Linux rather than copy it across, so the script he rates is a fresh run.
