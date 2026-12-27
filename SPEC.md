# Specification: "and so on and so forth"

Status: 2026-12-14 (editor and fact check decided). All decisions come from the concept document "and so on and so forth – Konzept" and from the owner's answers during implementation. This file is the binding basis for the implementation. When something changes, update this file.

## 1. What we are building

A self-hosted system that automatically turns scientific papers (or any documents) into **English podcast episodes** with two regular hosts and publishes them as a **private RSS feed** from a Raspberry Pi 5 (8 GB).

- **Goal:** episodes that work out a paper's **approach** thoroughly, sound natural and entertaining, and help with learning (curiosity, surprise, humour, good explanations).
- **Audience:** for now only the owner. Access exclusively via Tailscale.
- **Standalone:** documents arrive via an inbox folder or the web app. PaperPulse will connect later through the same API.
- **Name:** podcast title "and so on and so forth", short name `andsoforth` (repo, packages, containers).

## 2. Technical frame

| Area | Choice |
|---|---|
| Backend language | Python 3.12 |
| Backend | FastAPI, Uvicorn, SQLAlchemy 2, Alembic (migrations from the very first table), httpx |
| Database | PostgreSQL 16, **also locally** (via Docker). No SQLite. Image `pgvector/pgvector:pg16` from the start (has arm64); the `vector` extension and the `archive` table follow in milestone 5. |
| Frontend | React 19, Vite, Tailwind CSS v4, JavaScript (no TypeScript), one file per component |
| Script LLM | Mistral API (Large for brief, plan, editor and fact check; model and temperature per step in `config/pipeline.yaml`). Milestone 1 uses Mistral Large for **all** steps, dialogue included. |
| PDF to Markdown | Mistral OCR (detects block types such as title, table, equation) |
| Voices | Voxtral TTS 3 (`voxtral-mini-tts-3-0`) through the finished `renderer/` |
| Take verification | Voxtral Transcribe (`voxtral-mini-transcribe-3`), built into the renderer |
| Audio | ffmpeg (MP3 export, ID3 chapters, true peak) |
| Tests | pytest for the backend, Playwright for the UI |
| Deployment | Docker Compose on the Pi 5, reachable only via Tailscale |

Cost per episode (20 min): about $0.30 for speech (roughly 21,000 characters), plus OCR ($4 per 1,000 pages) and about 8 to 10 LLM calls.

## 3. Architecture

```
inbox folder ─┐
web app ──────┼─> API (FastAPI) ─> jobs table ─> worker ─> pipeline 0–8 ─> data/episodes/<id>/
PaperPulse ───┘                                                    │
                                                                   └─> data/feeds/*.xml, data/media/...
nginx: frontend + /api (proxy) + /feeds + /media ──Tailscale (HTTPS)──> AntennaPod / Apple Podcasts
```

**Docker Compose services:**

| Service | Job |
|---|---|
| `db` | PostgreSQL 16 |
| `backend` | FastAPI (API) |
| `worker` | same image as `backend`, runs `python -m andsoforth.worker`. Takes jobs from the `jobs` table (`SELECT … FOR UPDATE SKIP LOCKED`) and processes them one at a time. Also watches the inbox folder. No Redis needed. |
| `nginx` | serves the built frontend, proxies `/api` to `backend`, serves `/feeds` and `/media` straight from the data folder |

**Ports on the Pi:** PaperPulse uses `127.0.0.1:80` and Tailscale port `8443`. "and so forth" uses `127.0.0.1:8081` (nginx) and is published with `tailscale serve --https=8444` (ports configurable in `.env`). HTTPS is required because Apple Podcasts is unreliable with HTTP feeds.

**Data folder** (`data/`, Docker volume, not in Git):

```
data/
  inbox/                 PDFs (+ optional director's note <name>.txt), subfolder = channel
  episodes/<id>/         all intermediate results of an episode (see section 4)
  media/<channel>/       published MP3s, chapter JSON, transcripts, covers
  feeds/                 <channel>.xml and all.xml
  bible/                 global.yaml and <channel>.yaml (show memory, editable by hand)
  renderer/              the renderer's cache/ and budget.json
  failed/                failed episodes with their log
```

## 4. Pipeline

The pipeline separates "what is said" (brief, plan) from "how it is said" (dialogue). Every step writes its output to a file in `data/episodes/<id>/`. Any episode can therefore be restarted from any step, and it is easy to see where things go wrong. Every LLM call (prompt and response) is recorded in `data/episodes/<id>/llm_log/`.

- **Resuming:** a step counts as done when all its output files exist; outputs are written atomically. A run skips done steps. `--from-step N` deletes the outputs of step N and later (never `llm_log/` and never the raw OCR response) and runs them again. One run per episode at a time (Postgres advisory lock). Errors go to the `episodes.error` column and `error.log`.
- **`episode.json`:** written once when the episode is created. It holds the resolved profile (length, listener mode, banter, cold open, cast, arc), the director's note and the sources. Later changes to `config/profiles.yaml` do not change an episode that already exists.
- **Director's note:** `--note`, `--note-file`, or a `<name>.txt` next to the PDF.

| No. | Step | Input | Output (file) |
|---|---|---|---|
| 0 | Preparation | PDF(s), director's note | `00_source/<n>.md` (main text, appendix and references separated), `00_meta.json` |
| 1 | Brief per source | all three parts, labelled | `01_brief_<n>.json` |
| 2 | Episode plan | all briefs, episode profile, related past episodes, show memory | `02_plan.json` |
| 3 | Dialogue per segment, sequentially | the segment's sources, brief, plan, dialogue so far, character cards | `03_dialogue.json` |
| 4 | Editor: notes, then rewrite per segment | whole draft, plan, brief, paper, check findings | `04_notes.json`, `04_edited.json` |
| 5 | Fact check with corrections | script, brief, paper | `05_factcheck.json`, `05_script.json` |
| 6 | Performance version | final script | `06_performance.json` (renderer format) |
| 7 | Voicing and publishing | performance version, plan | `07_render/`, `episode.mp3`, `chapters.json`, `transcript.vtt/.srt`, `shownotes.md/.html`, feed entry |
| 8 | Follow-up | episode, script | archive entry (DB), proposals for the show memory |

### How an episode is built (owner's review of 2026-12-27, `docs/owner-review-20261227.md`)

These rules come from reading the first complete script end to end. They outrank
the style rules below when the two collide.

- **The core explanation outranks coverage.** When the budget is tight, the
  mechanism wins. A missing or rushed *result* is acceptable; a core idea that is
  not explained well is not. The goal is that the listener understands the paper.
- **The episode withholds its answer; every segment answers its own question at
  once.** A segment that reports (does it work, so what) opens with its verdict and
  then works out the nuances - the topic sentence of expository writing. A segment
  that *explains* must not: a derivation needs the listener holding a question, and
  announcing the conclusion first turns every turn into an assertion.
- **Depth means resolving a tension, not adding facts.** A second pass over an idea
  earns its place only if it answers an objection the first pass provoked, makes an
  asserted step feel necessary, or shows the idea under stress. More detail, more
  precision and more corroborating methods are not depth.
- **The key idea runs in three layers:** *build* (the mechanism as a derivation,
  concrete before abstract, with an analogy that carries the argument and a break
  that teaches; numbers last, as confirmation), *stress* (the objection, the
  historical wrong answer, or a perturbed equation - what would change if this
  number were different?), *land* (the concrete payoff, with a beat on the
  surprise). The build segment carries the largest word budget in the episode.
- **Re-saying one idea in another register is explanation, not repetition.** The
  "each thing said once" rule applies to claims, not to teaching the same idea as
  an image, then as arithmetic, then as a rule.
- **A number earns its place if it licenses a conclusion the sentence without it
  would not.** "Sixty-seven point six against sixty" fails, because "it won
  clearly" says the same. "Fifty-one of fifty-seven tasks" passes: that is breadth.
  "Forecasters expected this by mid-2023" passes: it converts a score into
  eighteen months. Scoreboards belong in the show notes, which are a study sheet.
- **A segment ends on the line that earns the next one.** Not on its own opening
  question, not on a verdict that should have opened it, and not on a footnote
  after the real ending.
- **A character trait is used where it does work, never as decoration.** Theo's
  "Compared to what?" needs a comparative claim to challenge; Nora's "No, no, but
  listen." needs something to contradict. Fired into an empty slot they are tics,
  and the code cannot catch it.
- **A host may hold the floor** for two or three consecutive turns while
  explaining something. The turn length limit is about spoken lines, not about how
  long one person may reason (see step 6).

### Step 0: Preparation
- Convert the PDF to Markdown with Mistral OCR. The raw OCR response is saved first (`00_source/<n>_ocr.json`), since it is a paid result. Use block types and headings to split it into **main text, appendix and references**. Nothing is deleted.
- **Split rule:** a references heading (also numbered or bold, e.g. "7 References", "**Bibliography**") starts the references; a heading "Appendix …" or "Supplementary …" starts the appendix; after the references, any new heading starts the appendix (lettered sections like "A Training details"). `00_source/<n>.md` holds the three parts in the order main, appendix, references, separated by `<!-- andsoforth:part … -->` lines, with `<!-- page N -->` markers for locating facts. `00_meta.json` lists the detected headings and their part, so a wrong split is easy to see.
- **Fallback:** if no appendix or references heading is found, everything stays in the main text and the episode's `review.md` gets a warning.
- Keep the metadata: title, authors, year, arXiv ID or DOI, link. A small LLM call reads them from the first page(s) of the OCR text; there is no call to arXiv or other services.
- **Inputs: a local PDF file only** (owner's decision 2026-12-13: papers come from many sources, the owner supplies the PDF). Later, PaperPulse sends its data through the API. The data model allows several sources per episode (a list); the single-source case is built first.
- Very long documents: treat each chapter as its own "source".

### Step 1: Brief (temperature 0.2)
JSON with:
- research question and why it matters
- **method in four parts:** intuition, how it works, why it works, what is new compared to earlier work
- key results with exact numbers; **every fact has an ID** (`F1`, `F2`, …) and a location in the paper
- **"the one thing to remember"**: the key message in one sentence
- weaknesses and limits, surprising points, technical terms with explanations, possible analogies, open questions
- important content from the appendix and references (e.g. an ablation study, the prior work the paper builds on)
- Rules from the review of the first Chinchilla run (prompt version 2, 2.1): when the abstract sums up more strongly than the detailed results ("uniformly"), the detailed result with its exceptions is a fact too; about 25 to 50 facts chosen for the episode, not every table row; the paper's own practical consequences are facts too; terms agree with the paper's definitions; differences between percentages are percentage points; an analogy's break names the mismatch that teaches something about the method.

### Step 2: Episode plan (temperature 0.5)
- **Story arc instead of the paper's structure:**

  | Part | Question | Share |
  |---|---|---|
  | Cold open (before jingle and greeting) | What is puzzling here? | about 3 % |
  | The problem | Why is this hard? | about 13 % |
  | The key idea | How do they solve it? (three layers, the largest part) | about 45 % |
  | Does it work? | Do the results hold up? | about 17 % |
  | So what? | What does it mean? | about 12 % |
  | Wrap-up | What stays? Callback to the cold open, outro "…and so on, and so forth." | about 10 % |

  The key idea went from 35 % to 45 % on 2026-12-27 (round 3 of the iteration
  loop, `docs/iteration-log.md`). Split over build, stress and land, 35 % left
  the build layer at 18 % of the episode, less than the single key-idea segment
  had in the script the owner judged too fast. The words come from `problem`,
  `does_it_work` and `so_what`, which his review licenses: "if one result is
  missing or too fast we would rather accept this". The build layer also keeps
  at least two fifths of the key idea's words, checked in code.

- Per segment: goal, key points (fact IDs), **word budget** (150 words per minute), leading host, source references, planned moments.
- **Leading means guiding the conversation towards the segment's aim, not speaking the most words** (owner, 2026-12-27). If the lead only steers at a few points and the narrative is better for it, that is correct. Talk share is a weak warning, never a rule.
- **A worked mini example says its own numbers.** The segment that carries one lists that example's numbers in `spoken_numbers` beside the paper's, up to seven instead of three, and is exempt from the number-density and `unplanned_number` checks: arithmetic the listener follows by ear is number-dense on purpose and produces intermediate results nobody can list in advance. Round 2 of the loop had the example dropped entirely because its numbers were unsayable, which left only its conclusion, the one part that teaches nothing.
- **Required moments per episode:** a hook in the cold open, "the one thing to remember" (hinted at, worked out, repeated in other words at the end), a prediction moment, at least one analogy and where it breaks, a worked mini example, a real point of disagreement, an interim summary after the hardest part, 2 to 4 light moments.
- Cold open: 2 to 4 turns, 20 to 40 seconds, varying type (surprising result, everyday situation, Theo's skepticism, a question to the other host, callback to an earlier episode). Never gives away the answer.
- At most one callback to the show memory per episode, and only if it fits naturally. (Until the show memory exists, milestone 5: none, and the cold-open type "callback to an earlier episode" is not offered.)
- **Checked in code** (violations go back to the model): segments follow the arc order and every arc part has at least one segment (a part may have several), the wrap-up is last, the cold open is first and 40 to 120 words, required moments are present (`hook` in the cold open; `one_thing_repeated` and `cold_open_callback` in the wrap-up), light moments per banter level (`off` 0, `light` 1 to 2, `playful` 2 to 4), only fact IDs from the brief, total word budget within the tolerance, at most "arc parts + 3" segments (nine for the standard arc), at least 150 words per segment outside the cold open (shorter segments make choppy chapters). **Warnings only** (to `review.md`): a host leads less than 35 % of the words outside the cold open, two neighbouring segments with the same lead (except before the wrap-up, which the sign-off host often leads).
- **How the plan tells the story** (plan prompt, version 2, after the review of the first Chinchilla run): the mechanism is explained once, by the most intuitive route; when the paper reaches its result in several ways, the others are corroboration in a sentence or two, not a segment each. About three numbers per segment at most, no architecture details unless the story depends on them. Each argument or limitation in one place only; side results in one sentence. The practical "so what" as the paper states it. The prediction is a question a listener can answer by gut feeling; the mini example uses small round numbers that show the mechanism. Light moments must be factually right.
- **`review.md` for the plan:** computed checks first (key results the plan does not use, a fact used in two or more segments between cold open and wrap-up, more than four numbers in a segment's key points, a segment without a planned moment, a part far from its share in the profile), then questions that quote the plan's choices, then the plan with the fact texts beside each key point, then the brief.
- **Sign-off:** every episode ends with the show's catchphrase "…and so on, and so forth." as the last spoken words. It is worked into the final sentence (e.g. "…and then it's scaling laws, and so on, and so forth."), not tacked on as a separate line. The hosts take turns saying it from episode to episode. The phrase appears nowhere else in the episode, so it stays special.
- **Who signs off:** stored as `signoff_by` (`nora` or `theo`) on the episode, taken from the plan. The plan step sets it to the other host of the **most recently finished episode** in the database (by `finished_at`, across all channels, excluding the episode itself; `nora` if there is none). It is not kept in a YAML file. Resume stays correct: as long as `02_plan.json` exists, its value is used unchanged; if step 2 runs again, it is derived again by the same rule, so an episode never influences its own sign-off. Episodes run one at a time, so two planned but unfinished episodes cannot collide.

### Step 3: Dialogue per segment (temperature 0.7 to 0.8)
- Segments are written **one after another**. Each call receives its segment's sources **in full** (no retrieval), the brief, the whole plan, the dialogue so far and the character cards.
- Each turn lists the fact IDs it uses (a field that is not read out).
- General knowledge for analogies and background is allowed but never presented as a claim of the paper.
- Segment transitions: the first speaker of a segment differs from the last speaker of the previous one. No phrases like "after the break".
- "In full" means the main text and the appendix; the references are covered by the brief's prior work. The parts that are the same for every segment (paper, brief, plan, character cards) come first in the prompt and the dialogue so far and the segment last, so Mistral's prompt cache can reuse the prefix. About 35,000 input tokens per call for Chinchilla.
- **Greeting:** the first segment after the cold open (the first segment if there is none) opens with a short greeting after the jingle: the show's name, the two hosts, and the paper introduced by ear (what it is about, first author and colleagues, year). No "welcome back" while there are no earlier episodes.
- **Checked in code** (violations go back to the model, because later steps rely on them): valid speakers, fact IDs from the brief, the first-speaker rule, two to four turns in the cold open, and in the last segment the sign-off host's last turn ending with the catchphrase. Everything else is in the non-blocking checks (section 5).
- Each finished segment is saved in `03_segments/` at once; a resume continues with the next segment, so no paid segment is lost.

### Step 4: Editor (two passes)
Owner's decision 2026-12-14, after the dialogue v2 run on Chinchilla: the draft was clean by the code checks but short (82 %), repetitive across segments, an interview in places, and weak on "why". Step 3 writes each segment without seeing the later ones, so the editor works on the episode as a whole. It rewrites rather than returning a list of edits, because an edit list can cut but not add what is missing.
- **Pass 1, notes (temperature 0.4):** one call with the paper, brief, plan, character cards, the whole draft with turn addresses and fact IDs, and the code-check findings. Per segment: what to cut (with where it was said first), what to add, what to restyle, what to keep, and `keep` or `rewrite`. Saved in `04_notes.json` and shown in `review.md`.
- **Pass 2, rewrite (temperature 0.6):** one call per segment, in order, with the notes and the edited segments so far. The same hard rules as step 3 and a tighter length range (90 to 115 % of the budget, one retry). A segment marked `keep` is copied if it is within that range and its first speaker still differs from the previous segment's last; otherwise it is rewritten. Each segment is saved in `04_segments/` at once.
- **The checklist** (in `prompts/editor.md`): each thing said once at its best place; the mechanism and why it works; the planned moments land (a host commits to a guess before the reveal, the analogy's instructive break, example arithmetic against the best alternative, a real disagreement); a conversation, not an interview; no filler; two distinct voices; jokes that do not delay an explanation and are not forced; numbers by ear; every segment reaches its budget with substance.
- The shared context comes first in both passes (paper, brief, plan, cards, draft, findings), so the prompt cache reuses it from the notes call through every rewrite.

### Step 5: Fact check (temperature 0)
One call with paper (main text and appendix), brief and the edited script with turn addresses. The result is first an **audit** of every claim, turn by turn (claim, category, evidence with the paper's location or the worked arithmetic, verdict); every turn with fact IDs must be audited (checked in code). Code marks turns with absolute words ("every", "always", "strictly") and stated causes ("because", "that is why") for a second look. Version 1 had no audit and found nothing on a script with three known errors. Then a short check of the method's description and a list of findings (turn, claim, problem with the paper's location, kind: wrong, misleading, imprecise or unsupported, and the corrected text of the whole turn), applied in code; the speaker stays. Corrections are local, so a list is the right form here. Hard rules: the turn exists, every turn with fact IDs is audited, a finding for exactly the turns with a claim that is not correct, one finding per turn, fact IDs from the brief, a corrected last turn still ends with the catchphrase. Explicit targets (from the Chinchilla scripts): made-up arithmetic and examples that beat a straw man, summary claims without the paper's exceptions, one cause presented as the only one, claims not in the paper, terms against the paper's definitions, the hosts claiming the paper's work, abstract against table, overclaims against the paper's own caveats, and logic errors in an exchange. Output: `05_factcheck.json` (the report) and `05_script.json` (the final script).

### Step 6: Performance version
- Mistral annotates the script with `prompts/performance.md` (taken from `renderer/PERFORMANCE_PROMPT.md`). Output in the renderer format (`speakers`, `turns` with `gap`, `cut_off`, `reactions`, tags).
- Then deterministic code: spell out numbers, abbreviations and symbols, apply the pronunciation dictionary, split turns over 35 words, validate the format.
- Key rules (details in the prompt and in `docs/tuning-log.md`): write spoken English, no one-word sentence with a full stop at the start of a turn ("So." causes 2 s of silence), no ellipses, no `[emotion=confident]`, no `[pace=…]` in the script (the renderer adds Theo's `[pace=moderate]` itself).

### Step 7: Voicing and publishing
- `renderer.render(...)` produces `episode.wav` (stereo, −16 LUFS) and a report. The renderer stays a standalone package using only the standard library; its working folders (`cache/`, `runs/`, `budget.json`) live in `data/renderer/`.
- ffmpeg: MP3 (stereo, 128 kbit/s, 44.1 kHz), true peak −1.5 dB, ID3 tags (title, channel, cover, chapters).
- **Chapters** in three forms: embedded in the MP3 (ID3), as Podcasting 2.0 chapter JSON (`podcast:chapters`), and as a timestamp list in the show notes. Chapters = the plan's segments, times from the renderer.
- **Transcript** from script and timeline (no speech recognition), as WebVTT and SRT with speaker names, referenced via `podcast:transcript`.
- **Show notes as a study sheet** (from brief and plan, not from the dialogue): one sentence on what it is about, the one thing to remember, three key points, a glossary of 3 to 6 terms, chapter list, source(s) with authors, year and link, references to earlier episodes, a note "AI-generated, the hosts are fictional, the paper is authoritative".
- **Feeds:** one feed per channel plus `all.xml`. Fixed GUID per episode, number per channel, `<itunes:block>yes</itunes:block>`. Only fully completed episodes are published; otherwise `data/failed/<id>/` with the log.
- **Cover** per channel, generated by code (typography, channel colour, title, channel name), 3000 × 3000 px.

### Step 8: Follow-up
- Archive: topics, keywords, a brief summary and an embedding (Mistral Embeddings) per episode, used for "related past episodes" in step 2.
- Show memory: at most 1 to 3 new entries per episode, only what really sticks. Each entry is either **global** (topic-independent: relationship moments, personal running gags, bets) or **channel-specific** (subject-matter gags, opinions on topics, papers covered). A used entry rests for a while; old entries can be retired.

## 5. Prompts and steering

- **Structured output:** Mistral with a JSON schema. Pydantic validates the result; on failure the exact error goes back to Mistral (up to 2 retries).
- **Prompts as versioned files** in `backend/andsoforth/prompts/`. Context in XML tags (`<paper>`, `<brief>`, `<plan>`, `<dialogue_so_far>`).
- **Length:** standard 15 minutes; the plan may deviate by ±30 % depending on the paper. A segment below 70 % or above about 130 % of its word budget is requested again, **once**, with the measured word count in the request. If the retry is still outside the range, it is kept and noted in `review.md`. The editor (step 4) holds each segment to 90 to 115 % of its budget, with the same single retry.
- **Temperature per step** as in section 4; model per step in the configuration.
- **Checks in code** (no LLM): valid speakers, maximum turn length (`show.yaml`, raised from 35 to 70 words on 2026-12-27: the 35-word rule is the only performance rule in `docs/tuning-log.md` with no listening test behind it, and it describes spoken *lines*, which step 6 produces by splitting long turns), no stage directions ("she said thoughtfully"), no brackets except Voxtral tags, no Markdown, no emojis, a list of banned phrases (including "delve", "fascinating", "game-changer", "Welcome back", "Great question"), pet phrases at most once per episode, the sign-off "and so on, and so forth" exactly once and only in the last turn, talk share over the episode (each host 40 to 60 %); **no per-segment talk-share rule** since 2026-12-27, because leading is not talking. Also from the listening tests: no one-word sentence with a full stop at the start of a turn, no ellipses. Added in milestone 1: no em or en dashes, no digits (numbers are spelled out), at most two numbers per turn and about two per hundred words in a segment (numbers by ear, from the plan review). Pet phrases also only by their owner. Also added in milestone 1: the same fact ID in two or more body segments (cold open and wrap-up excluded), and a host asking three or more questions in a row within a segment (an interview, not a conversation), as input for the editor. Turns are addressed as `S3.4` (segment S3, fourth turn). The checks run after steps 3, 4 and 5. They do **not** block: their findings go to the editor (step 4) as input and the remaining ones into `review.md`.

**Three levels of steering:**

| Level | Content | Where |
|---|---|---|
| Show configuration | name, hosts, style rules, banned phrases | `config/show.yaml` |
| Episode profile | format, length, listener mode, cast, tone, cold open | `config/profiles.yaml`, selectable per episode |
| Director's note | free text, e.g. "focus on the method" | `<name>.txt` next to the PDF in the inbox, field in the web app/API |

- **Formats:** `briefing` (about 8 min: cold open, key idea, does it work?, wrap-up), `standard` (about 15 min, full arc), `deep_dive` (about 25 min, more method segments and examples), `debate` (Nora and Theo take opposing positions). Each profile in `config/profiles.yaml` lists its arc parts with shares that sum to 100 %; `standard` uses the shares from section 4.2, the others are proposals until the owner has heard them.
- **Listener mode:** `curious` (technically interested layperson), `practitioner` (knows the field), `expert` (wants the core quickly). Default: `expert`.
- **Tone (`banter`):** `off`, `light`, `playful`. Default: `playful`.
- **Cold open:** `cold_open: on` (default) or `off`.

## 6. Characters

Two regular hosts: competent, likeable, dry-witted. No fixed roles: both explain, both question; the plan decides who leads a segment. Biographical details live only in the character cards (`config/cast.yaml`) and the show memory; the LLM does not invent new ones.

| Character | Role | Voice (Voxtral 3) | Appears |
|---|---|---|---|
| Nora | The tinkerer: former experimental physicist who builds ML systems. Excited by elegant mechanisms, rebuilds methods in her head, analogies from kitchen and workshop. Speeds up when excited, then sums up briefly. Weakness: goes off on tangents. | Sky `voice_1786` (UK) | always |
| Theo | The skeptic: former industry data scientist. Short sentences, understatement, "Compared to what?", "Who would actually use this on Monday?". Admits it when convinced. Reacts audibly to teasing ("Heh, …"). Weakness: sometimes takes statistics too seriously. | Hugo `voice_3149` (UK) | always |
| Iris | Occasional: historian of science with a computer-science degree, was a postdoc at Nora and Theo's institute. Tells where an idea comes from; historical references **only** from the paper's related work and bibliography. | Mary `voice_1787` (UK) | trio or stand-in |
| Guest | Fictional expert per episode, generated by Mistral from the same card template. Never a real person, never the authors. Appears in 1 to 2 segments. Guests who work well are saved to the channel. | Pool: James `voice_3150`, Sheila `voice_478`, Margaret `voice_447`, Rob `voice_485` | optional |

- Nora and Theo shared an office during their PhDs. Nora pushes, Theo brakes, and both know that this makes the explanations better. They tease each other, never at the expense of the other's knowledge.
- **Cast (`cast`):** `duo` (default), `trio`, `stand-in` with `absent: nora|theo` (Iris steps in, the absence is explained in passing), `guest`, later `auto`.
- **Humour:** dry, coming out of the content, never at the expense of the explanation. 2 to 4 light moments per episode.
- **Character card** (template for hosts and guests): name, voice, role, background, fields of expertise, what excites them, what annoys them, typical questions, way of speaking, pet phrases (max. 2), how they disagree, what they would never do, weakness.

## 7. Channels and show memory

- A **channel** is a podcast series with a subject area, its own feed, cover, memory and default profile (`config/channels/<channel>.yaml`).
- **Three levels:** character cards (fixed, changed only by hand), global host memory (`data/bible/global.yaml`), channel memory (`data/bible/<channel>.yaml`). Subject-matter references stay within the channel; personal ones may appear anywhere.
- References to past episodes only within the same channel.

## 8. Web app (after the core)

- Upload papers (PDF), choose channel, format, cast and director's note, see the status of each episode (step, errors, cost), listen in the browser with chapters, transcript and show notes, view and edit the show memory, restart failed episodes from a given step.
- Listening on the go happens in the podcast app (AntennaPod on Android, later Apple Podcasts on iPhone), not in the browser.

## 9. Data model (first draft)

| Table | Key fields |
|---|---|
| `channels` | slug, name, color, default_profile, feed_title |
| `episodes` | id, channel_id, number, title, status, current_step, profile, cast, banter, cold_open, director_note, signoff_by, duration_s, cost_chars, created_at, finished_at, published_at, error |
| `sources` | id, episode_id, position (the `<n>` in `00_source/<n>.md`), kind (pdf, arxiv, text; only `pdf` is used for now), title, authors (JSON list), year, url, doi, arxiv_id (if found in the text), path |
| `jobs` | id, episode_id, start_step, state (queued, running, done, failed), attempts, locked_at, log, created_at |
| `archive` | episode_id, topics, keywords, summary, embedding (milestone 5, with the `vector` extension) |

Files stay in the file system (`data/episodes/<id>/`); the database holds status and references.

- **Episode ID:** readable text, also used as the folder name: `<YYYYMMDD>-<slug>-<4 hex>`, e.g. `20261213-chinchilla-3f2a` (date of creation, slug from the title or file name, random suffix against collisions).
- **Episode status:** `new`, `running`, `stopped` (halted on request before the final step, `--to-step`; does not count as finished), `failed`, `finished`, `published`. Allowed values are CHECK constraints (plain strings, no Postgres enums), likewise `signoff_by`, `sources.kind`, `jobs.state` and steps 0 to 8. The episode number is unique per channel and assigned on publishing. Deleting an episode deletes its sources and jobs; a channel with episodes cannot be deleted.
- **`finished_at`:** set when the pipeline has completed every step it was asked to run (in milestone 1: through step 5). `published_at` is set only when the episode is in the feed (milestone 3).

## 10. Milestones

Each milestone ends with an acceptance check by the owner.

1. **Skeleton and script (steps 0 to 5):** repo structure, configuration, Postgres with Alembic, Mistral client with a mock for tests, CLI `python -m andsoforth run <pdf> --channel <channel> --profile standard`, plus `resume <id> [--from-step N]` and `status`. Per episode a `review.md` for reading: metadata, the one thing to remember, plan overview, final script, fact-check report, remaining check findings and warnings, length and tokens. Only the duo cast; no archive and no "related past episodes" yet. *Acceptance:* three real papers (Chinchilla, BatchNorm and a third one from the owner) produce scripts that the owner reads and rates **before** any audio is made.
2. **Performance version and sound (steps 6 and 7 without the feed):** performance prompt, renderer integration, MP3, chapters, transcript, show notes. *Acceptance:* one complete, listenable episode.
3. **Automation on the Pi:** Docker Compose, worker with the `jobs` table, inbox, feeds, nginx, Tailscale port. *Acceptance:* drop a PDF into the inbox; later the episode shows up in AntennaPod.
4. **Web app.** *Acceptance:* upload, status, player, restart from a step.
5. **Extras:** step 8 (archive, memory), several channels, trio, stand-in, guests, notifications (e.g. ntfy), backup to Nextcloud.

## 11. Open points

- From the voicing work: context length of 2 or 6 lines, a curated reaction library, `phoneme_hints`, a calm example context for the first line, real jingles.
- Confirm the official price of Voxtral TTS 3.
- Whether Apple Podcasts really fetches the feed through Tailscale will be tested with the iPhone.
- Several sources per episode and the "radio" (a showrunner across several episodes) are planned in the data model but built later.
- Pin a dated Mistral Large model ID instead of `mistral-large-latest`? The API does not report the resolved version (`docs/llm-notes.md`).
- Mistral Large reasons internally and bills the reasoning as completion tokens (confirmed, `docs/llm-notes.md`). Cheap per call, but it raises the LLM cost per episode in section 2; measure it over a full script run. Whether reasoning can be switched off for simple calls (metadata) is open.
- Owner review of the config proposals: extra banned phrases, Nora's pet phrase, inferred card fields, arc shares of `briefing`, `deep_dive`, `debate` (`config/README.md`).
- Channel for papers outside machine learning (only `ml` exists so far).
