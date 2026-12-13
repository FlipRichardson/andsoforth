# Tuning log: Voxtral TTS 3 for "and so on and so forth"

Model `voxtral-mini-tts-3-0`. Cast since R12: **Nora = Sky (`voice_1786`), Theo = Hugo (`voice_3149`)**. Before that Nora = Margaret (`voice_447`); Theo = Rob (`voice_485`) up to R05, Hugo from R07.
Each round lived in `runs/RNN_name/` with `report.md` and `lines.json`. Paid takes were in `cache/tts/`. `budget.json` counted characters per session and round (limit 50,000 per session without asking).

*Note for this repo: the runs, the cache and most test scripts stayed in the tuning folder. The final scripts are in `examples/`; the tools are in `renderer/tools/`; the prompt formerly called `SPRECHFASSUNG_PROMPT.md` is now `renderer/PERFORMANCE_PROMPT.md`. The owner's listening verdicts were given in German and are translated here.*

## Documentation check (2026-12-12)

Sources: generate-speech, emotion-tags, voices, audio overview, transcribe-files, limits.

- `conversation_history`: the docs require alternating roles and a context that ends with `user`. They do not say it must start with `user`. Assistant turns need `text`.
- **No `seed`, no temperature, no speed.** Every take is random. A/B comparisons with the same takes are only possible through the cache.
- `expressiveness` 1.0 to 5.0, no default stated. `instruction` (style instruction) is "not available at launch".
- **Contradiction on pace tags:** the tag page lists `very-slow`, `slow`, `moderate`, `fast`, `very-fast`; the limits page only `slow` and `fast`. To be checked later.
- Unknown emotion values are silently ignored, i.e. not validated.
- Sounds according to the docs (not exhaustive): `[um] [uh] [laugh] [breath] [sigh] [gasp] [sniff] [cough] [throat clearing] [yawn] [chuckle] [laugh hard] [gasping]`.
- **Transcription:** timestamps per segment only. `timestamp_granularities=word` returns HTTP 400. This limits plan items 4/5: words can be checked, but reactions cannot be placed word-accurately.
- The transcription model ID is inconsistent (`voxtral-mini-transcribe-3` versus `-3-0`). To be checked in R05.
- None of the pages read state prices.

## Before this log (R01 to R03)

See `voxtral-tuning-brief.md`: context wins. Do not set `expressiveness` (at 4.5 strange laughter and a voice break). No "…", no `[pace=slow]` for Theo, "Ha" instead of `[chuckle]`. Quality check and levels as in prototype v3.

---

## R04_fundament (2026-12-12)

**Hypothesis:** the module reproduces the R03 standard version, and the cache makes repetitions free.

**Change:**
- Prototype rebuilt as `renderer/`: api, audio, store (cache and budget), render (context, takes, mixing, report).
- New check, as requested: a take is regenerated if its level is below target − 12 dB. That is −34 dB for speech and −40 dB for reactions, by the same logic "the target cannot be reached without more than +12 dB".
- If all takes fail, the last one no longer wins automatically. The least bad one wins: not too quiet, fewest problems, duration closest to the expectation.
- An HTTP error now only stops the run at that line. Everything paid stays in the cache, and a new start resumes there.

**Format decisions** (extension or interpretation of the brief's format):
- `gap` = pause **before** this line, as in the prototype. Ignored for the first line. Values: overlap −0.25, quick 0.13, normal 0.30, beat 0.50, long 0.80 s, each ±15 %, randomness with a fixed seed.
- After a `cut_off` line the next line should have `overlap`. The interrupted line fades out over 0.15 s, starting 0.15 s after the next line begins.
- Reactions: `after_sentence: N`. The end of sentence N is estimated from its share of the text and then moved to the nearest speech pause (≥ 0.12 s, at most 1 s away). `at_fraction` is an alternative.
- `meta.changes` and `meta.listen` in the script feed the report. `{t:N}` becomes the timestamp of line N, `{t:N.K}` that of reaction K.

**Context test (single call, 48 characters):** a context `[assistant (Theo line 1 + text), user (Nora line 2)]` is **accepted** (HTTP 200, 1.3 s, no inner silence). → From R05, `history_leading_assistant: true`: Theo's own previous line stays in the context even when it is at the start of the window.

**Measurements:**
- 7 lines and 2 reactions, 27.2 s.
- Line 1 (Theo, "So. They beat…"): takes 1 and 2 rejected. After "So." (0.4 s) came 2.2 and 2.6 s of silence; take 3 was fine. The same line had already failed twice on silence in R03.
- Line 3 (Theo): 0.8 s for 6 words, raw level −29.5 dB. The check barely lets it through (limit 0.35 × expected duration). Suspicion: swallowed or rushed.
- Reaction "Mm-hm.": take 1 practically silent (−80 dB, 0.1 s) and rejected.
- Raw levels of the good takes: −21.8 to −29.5 dB.
- A second run cost 0 characters: same takes, same timestamps.
- **Characters:** 693 (render) + 48 (test) = 741. Session: 741 / 50,000.

**Observations and hypotheses (not yet tested):**
- *"So." as a one-word sentence at the start of a line causes long silence.* Candidate for the performance version: start with a comma ("So, they beat…"). R05 avoids the pattern in the reference text.
- The test take came back at exactly −22.0 dB. Its context consisted of already-levelled R03 clips (−22 dB). In the renderer the context goes out unlevelled, and raw levels vary. Hypothesis: output loudness follows the context. A later test could level the context for more even raw levels and fewer bad takes from takes that are too quiet.

**Listening verdict (2026-12-12):**
1. Overall: Theo's voice breaks once in the middle of the dialogue (timestamp to be asked). Somewhat unemotional overall.
2. **Line 3 (0:05.4): broken signal.** This is the 0.8 s take that the duration check let through. The check is too lenient here.
3. Reactions: volume fine, "intuitively a touch too fast", i.e. probably placed slightly too early.
4. Line 5 (beat, 0:08.9): the pause is fine, but the intonation only half fits. Theo actually wants to *correct* Nora, and `[emotion=sarcastic]` does not capture that. Line 7 (0:24.4): the pause is fine, but "Okay. That's annoyingly interesting." sounds oddly stressed. Again a one-word sentence at the start.
5. Confirmed: the silence in line 1 comes right after "So."
6. The context test clip sounds normal.

**Decision:**
- The module is the basis.
- Context with a leading assistant turn: from R05.
- The check for too-short takes is demonstrably too lenient and will be tightened before R05. Back-transcription is added.
- One-word sentences at the start of a line ("So.", "Okay.") go on the list of suspects.
- Theo "breaks off often" (voice break in R03 and R04, broken take in R04). Suggestion to the owner: compare Rob against James (`voice_3150`); approval pending.

**Addendum to the listening verdict:** the voice break from item 1 was at 0:05, i.e. in line 3. It was the same broken take; there was only *one* defect. Reactions: rather "too dense", hard to say. To be handled in the timing round.

---

## Research: other people's experience with Voxtral TTS 3 (2026-12-12)

- Most common criticism in tests: default voices sound **"rushed and flat"**, emotions "read rather than acted". This fits "Theo flat" and "reactions too dense".
- One test (dev.to, voice Mary): `[emotion=excited]` without audible effect, `[emotion=anxious]` ignored, `[pace=slow]` exaggerated. `[pace=moderate]` worked as a reset. There, tags only affected their own sentence, not the paragraph. This contradicts the docs ("until the next tag") and will be checked later.
- `[sigh]`/`[laugh]` work but sound "as if on cue".
- Numbers, names and dates are sometimes misread ("3 April 2026", "0800"). `phoneme_hints` did not help with a name there. → Spell out numbers.
- No reports found about voice breaks, silence, gibberish or specific voices.
- Price according to a review: $13 per million characters. The session budget of 50,000 characters thus corresponds to about $0.65.
- Sources: dev.to/ritza (Voxtral vs ElevenLabs), github.com/JumpLink/sprechstunde PR 55, github.com/antaymard/voice-server PR 8, kompozy.io, eesel.ai.

---

## R05_referenz (2026-12-12)

**Hypothesis:** a realistic section (Chinchilla, about 1 min, 12 lines) becomes the fixed comparison basis. With back-transcription, broken takes are detected automatically.

**Change:**
- New reference text `scripts/r05_referenz_chinchilla.json`. Facts and sources are in the script's `meta`.
- `history_leading_assistant: true`.
- Back-transcription with `voxtral-mini-transcribe-3` (this ID works). When counting errors, digit sequences are merged into one token, interjections are ignored and "gonna" is read as "going to". Names are sent as `context_bias`.
- Rejection at ≥ 2 word errors, **any invented word**, or 1 error at an error rate above 15 %.
- Validated on R04: line 3 (broken) → "anything" missing. All intact lines have 0 errors.

**Course of the round:**
1. Duration rule tightened to 0.5 × expected as a test. Result: line 4 ("So it just read a lot more.") was rejected 3×, although all takes were word-accurate. Rob speaks short lines at about 5 words per second. → **Back to 0.35.** The transcription takes over detecting missing words. Cost of the failed attempt: 54 characters.
2. **Line 11 (Nora, `[emotion=confident]But the headline survived…`): gibberish at the start of the line in 3 of 3 takes** ("Popadintal Perfumatus", "Hoffing", "Hoppy, picker"). The first rule only checked missing words. → Invented words now count too.
3. Diagnosis (`tools/probe_r05_line11.py`, 314 characters): **tag without context 0/2 gibberish, context without tag 0/2.** Only the combination of `confident` and context is affected. Other tags with context ran cleanly (skeptical, curious, amused, playful, appreciative). → Line 11 in the reference text without a tag.

**Measurements (final):** 12 lines and 1 reaction, 1:00.7. All lines with 0 word errors. Raw levels −20.8 to −24.4 dB (reaction −29.5). The context still goes out unlevelled, but the spread is smaller than in R04 (−21.8 to −29.5).

**Characters:** round total according to the counter **1,898** (first run 1,284; lines 11/12 again 150 + 88 + 62; diagnosis 314). Session after R05: 2,639.

**Listening verdict (2026-12-12):**
- **Far too fast overall, "could be a lot slower".** Measured: Nora 2.6 to 3.6 words/s, Theo's short lines 4.3 to 5.5 words/s (lines 4, 8, 10). It does not get faster over time, so there is no build-up through the context.
- Numbers (line 3): read naturally.
- Interruption "Llama" (line 8): "basically no pause in it". It does not feel like cutting in, more like a seamless continuation. → Timing round.
- Confirmed: `confident` + context gives gibberish (C). Without the tag (B) or without context (A) it is clean.

**Decision:** the reference text stays. From now on, tempo is the main problem.

---

## R06_stimmen (2026-12-12)

**Hypothesis:** Theo's flatness and occasional breakdowns are partly due to Rob. Another male voice sounds livelier.

**Change:** only Theo's `voice_id`. Nora's takes are frozen from R05 (new option `--freeze R05_referenz:NORA`), voice via `--voice THEO=…`. Candidates: James (US), David, Fred, Hugo, Howard (UK). Rob = R05.

**Measurements:** see `runs/R06_stimmen/report.md`. All 0 word errors. Fred speaks much faster (4.5 words/s versus 3.1 to 3.6). James and Fred had 1 rejected take each.

**Characters:** 2,086. Session: 4,725 / 50,000.

**Listening verdict (2026-12-12):**
- **Hugo: best so far**, but the reaction to the content sounds "somehow odd".
- Howard: okay, unemotional, partly a bit quiet.
- Fred: somewhat better, but far too fast.
- David: not so good. James: not so good, hardly any expression.
- Rob (R05): see above, flat.

**API query for voices (free, `GET /v1/audio/voices?offset=N`):** 66 voices. The English Voxtral 3 voices are exactly the 11 from the docs: men Rob, James, Hugo, Howard, Fred, David (all tested), women Margaret, Sheila, Harriet, Mary, Sky. Voxtral 3 presets have `kind=pvc`, the old Voxtral 2 presets (Paul …) `ivc`. According to the API docs, `conversation_history` needs a pvc voice. A custom cloned voice would probably have no context (not tested). No endpoint for voice samples was found (`/sample` → 404).

**Decision:** Hugo is the favourite for Theo. The owner confirmed: **Theo = Hugo (`voice_3149`) from R07.**

---

## R07_tempo (2026-12-12)

**Hypothesis:** the tempo (listening verdict R05: "far too fast") can be lowered, either by post-processing or by making the model itself speak slower.

**Change:**
- New basis with Hugo (`basis/`).
- Variants, each with one change against the basis:
  - (a) post-processing with WSOLA time-stretching to 90 % and 85 %, same takes. New: `audio.time_stretch`, setting `tempo`.
  - (b) **context audio slowed to 85 %** before sending it to the model (`history_tempo`).
  - (c) `[pace=moderate]` before every line (`text_prefix`).
- New CLI option `--set key=json`.

**Measurements (words/s Nora / Theo):**

| Version | Nora | Theo |
|---|---|---|
| Basis | 3.00 | 3.50 |
| post-processed 90 % | 2.70 | 3.15 |
| post-processed 85 % | 2.55 | 2.98 |
| context 85 % | 2.57 | 3.07 |
| pace=moderate | 2.88 | 2.99 |

- **The model adopts the tempo of the context** almost 1:1 (85 % context → 86 % speaking rate for Nora). This confirms Mistral's statement that tempo is read implicitly from the conversation. Exception: line 1, which has no context.
- `[pace=moderate]` slows Theo, Nora hardly.
- Time-stretching: pitch stable (Nora 264 → 261 Hz, Hugo 133 → 130 Hz), transcription still error-free.
- Theo's short lines stay fast in all versions (3.7 to 5.8 W/s).

**Characters:** 3,495. Session afterwards: 8,220.

**Listening verdict:** not judged separately. The owner did not compare the variants but went straight to R08–R10. In the rounds after that (all with `history_tempo 0.85`) there was no more criticism of the overall tempo, only "Theo a bit slower" (R15).

**Decision:** `history_tempo 0.85` is the default (confirmed indirectly). Post-processing (`tempo`) stays as a tool but is not in use. Whether time-stretching causes audible artefacts has not been judged.

**Idea for later:** line 1 has no context and therefore stays fast. A prepended "example context", for instance a short, calm exchange as an opener, could solve this and set the tone at the same time.

---

## R08_sprechfassung (2026-12-12)

**Hypothesis:** part of the gap to NotebookLM is due to the text. Lines written as spoken language sound more like a conversation.

**Change:** `scripts/r08_sprechfassung.json`, same content, spoken style:
- interjections, fillers, `[uh]`, repetitions, a rhetorical question
- Theo's laugh "Ha" as a reaction to the analogy
- a closing line from Nora

Settings as in `R07_tempo/kontext_85`.

**Measurements:**
- 13 lines and 2 reactions, 1:28.8 (written version 1:10.1).
- **All 15 takes clean on the first attempt**, no word errors.
- Tempo Nora 2.38 / Theo 3.18 W/s.

**Characters:** 1,451. Session afterwards: 9,671.

**Listening verdict:** not judged separately (straight on to R09/R10). All later rounds the owner liked (R12, R16) build on the performance version.

**Decision:** the performance version is the default and the basis of the rules in the recommendations. Which individual elements (interjections, `[uh]`, repetitions) help most has not been judged separately.

---

## R09_theo (2026-12-12)

**Hypothesis:** Theo sounds odd because tags and content do not match, or because the default expressiveness gives too little.

**Change:** basis `R07_tempo/kontext_85`, Nora frozen. (a) Theo without tags (`strip_tags_for`). (b) Theo with `expressiveness` 2.0 (`speaker_params`, Theo only).

**Measurements:** all takes clean on the first attempt. Theo's tempo: with tags 3.07, without 3.03, expr 2 2.82 W/s.

**Characters:** 682. Session afterwards: 10,353.

**Listening verdict (2026-12-12):** "Theo is still bad and unenthusiastic." None of the three variants solves the problem. R07/R08 were not judged separately.

**Decision:** tags, expressiveness 2 and the choice among male voices are not enough. Next test: is there any voice that can carry the role? (R10)

---

## R10_frauenstimmen (2026-12-12)

**Hypothesis:** Theo's flatness comes from the male voices. A female voice speaks the same lines more lively. If no voice can, the problem lies with Voxtral or with line-by-line generation.

**Change:** R08 with Nora frozen, Theo's role voiced by Sheila, Harriet, Mary and Sky.

**Measurements:** all word-accurate on the first attempt. Theo's tempo: Sheila 2.65, Harriet 3.59, Mary 3.25, Sky 3.07 (Hugo 3.18). Sheila's "Mm-hm" is 1.5 s long and breathy (−37 dB raw). 3 × HTTP 500 with Mary, caught by retries.

**Characters:** 1,884. Session afterwards: 12,237.

**Listening verdict (2026-12-13):** Harriet not good. **Mary better.** Sheila okay, but "doesn't sound quite real". **Sky about as good as Mary.**

**Decision:** Mary and Sky go into a test with new material together with the best male voices (R11).

---

## R11_neue_dialoge (2026-12-13)

**Hypothesis:** the verdicts depend on the Chinchilla text. With new dialogues and other roles for Theo (dry humour, real enthusiasm, Theo as the explainer) it becomes clear whether a voice can carry the role.

**Change:** two new scripts `scripts/r11_lottery_ticket.json` and `scripts/r11_grokking.json` (performance version, `history_tempo 0.85`). Theo = Hugo, Fred, Mary, Sky. Nora is generated with Hugo and frozen for the other three.

**Measurements:**
- All takes clean and word-accurate on the first attempt.
- Theo's tempo A: Hugo 3.59 / Fred 3.83 / Mary 3.43 / Sky 3.11.
- Theo's tempo B: Hugo 2.33 / Fred 2.99 / Mary 2.56 / Sky 2.42 W/s.
- In B, where Theo has a lot of context from himself, he speaks noticeably slower.

**Characters:** 5,964. Session afterwards: 18,201.

**Budget counter mishap:** at midnight the default session (date) switched to 2026-12-13 and the entries were counted separately. Merged. The session now persists as long as the last booking is less than 8 h old (`renderer/__main__.py: current_session`).

**Listening verdict:** not judged separately. The owner then directly asked for Hugo + Sky (R12), i.e. Hugo as the best Theo and Sky as Nora.

**Decision:** Fred and Mary dropped as Theo (implicitly). Dialogues A and B stay as additional test material.

---

## R12_nora_sky (2026-12-13)

**Hypothesis (owner's request):** Sky as Nora, with Hugo as Theo, makes a better pair.

**Change:** only Nora's voice (`voice_1786`). Theo (Hugo) frozen from R08 and R11. Three dialogues: Chinchilla performance version, Lottery, Grokking.

**Measurements:** all takes clean on the first attempt. Nora/Sky 2.62 / 3.13 / 2.43 W/s.

**Measurement fixes:**
- The transcription writes "90%". The comparison now translates "%" into "percent" (previously a false flag "percent missing").
- Timestamp rounding showed "0:60.0"; fixed.

**Characters:** 2,012. Session afterwards: 20,213.

**Listening verdict (2026-12-13):** "The combination is quite good." **Sky is better than Margaret.** The pair Hugo + Sky works well; the two are easy to tell apart. (R11 was not judged separately; the owner went straight to R12.)

**Decision:** **new cast: Nora = Sky (`voice_1786`), Theo = Hugo (`voice_3149`).** Chosen by the owner. Open: Iris was Mary (UK) so far. Mary and Sky sounded "about equally good" to the owner, so possibly similar. The trio needs a test for distinguishability. Margaret (US) is now free and an obvious candidate.

---

## R13_timing (2026-12-13)

**Hypothesis:** the criticism "reactions too dense" (R04) and "interruption without a pause" (R05) can be fixed in the mix.

**Change:** same takes as R12 chinchilla, only remixed.
- v1: longer pauses (quick 0.25 / normal 0.45 / beat 0.75 s).
- v2: reactions +0.3 s (new setting `reaction_delay_s`).
- v3: deeper interruption (`overlap` −0.7 s, fade starting 0.1 s after the next line begins, over 0.1 s). The last word of the interrupted line is cut off.
- v4: all of the above.

**Thought for the performance version:** a real interruption needs text that is *allowed* to be cut off. The `cut_off` line should therefore continue past the point where the other person comes in.

**Characters:** 0.

**Listening verdict (2026-12-13):**
- Longer pauses (v1): "a bit better".
- Later reactions (v2): both fine. In v2 they blend a little into the next part; in v0 they are more clearly separated. "Sometimes this, sometimes that."
- Deep interruption (v3): "like someone really cutting in".
- v4 (everything): "pretty good".

**Decision:** v4 becomes the default. Reaction delay random between 0 and 0.3 s.

---

## R14_tags_laute (2026-12-13)

**Hypothesis:** with Sky and Hugo, some emotion and sound tags work and others break. The result is rules for the performance version.

**Change:** `tools/tag_matrix.py`: the same sentence in the same context (R12 lottery, 85 %), no tag versus 8 emotions versus 6 sounds or a text "Ha". One take per variant per speaker, no retakes.

**Measurements:**
- 30 variants, 29 of them clean.
- **Nora `[sigh]` → the transcription hears "Heh".**
- Sound tags lengthen the line: Theo `[um]` +1.7 s, `[sigh]` +1.3, `[laugh]` +1.2, `[breath]` +1.1, `[chuckle]` +0.5. Nora `[laugh]` +2.0 s, the others +0.4 to +0.5. Text "Ha": Theo +0.5, Nora +0.1.
- Emotion tags consistently make Nora 0.1 to 0.6 s faster. Hardly any effect on Theo, except `sarcastic` (+0.8 s).
- `confident` without gibberish here (single sample).

**Characters:** 1,481. Session afterwards: 21,694.

**Listening verdict (2026-12-13):**
- Nora: all emotions "pretty good", some "a bit over the top". Laughs and sighs good, the one laugh a bit long (`[laugh]`, +2.0 s). `[sigh]` sounds "a little" like a laugh.
- Theo: all good. After "Okay" sometimes a short pause, "which I think is quite good". Sigh, laugh and `[um]` okay.

**Decision:** the tested tags are allowed, used sparingly. `[laugh]` rarely, because it is long. A text "Ha"/"Heh" is the short alternative. `confident` stays banned because of R05.

---

## R15_trio (2026-12-13)

**Hypothesis:** Mary as Iris is easy to tell apart from Sky and Hugo, and the trio works with the existing context logic. With three speakers, the two others are merged into one `user` turn.

**Change:** `scripts/r15_trio_batchnorm.json` (Batch Norm, Ioffe & Szegedy 2015 versus Santurkar et al. 2018). Nora = Sky, Theo = Hugo, Iris = Mary, all newly generated. Pan Nora −0.35, Iris 0, Theo +0.35. Iris' character is not defined in the brief; for now she explains as the third host.

**Measurements:** 14 lines and 1 reaction, 1:06.2. All takes clean on the first attempt. Tempo: Nora 3.12 / Iris 2.80 / Theo 3.18 W/s.

**Characters:** 1,254. Session afterwards: 22,948.

**Listening verdict (2026-12-13):**
- Sky and Mary are easy to tell apart.
- "Already quite an okay conversation", the "Mhm" was good. At this tempo it still feels "a bit arranged".
- **Theo should react more when Nora teases him** ("with a heh or whatever"), and speak a bit slower.
- Names (Ioffe, Szegedy): "acceptable", don't have to be perfect.
- The owner provides Iris' profile: historian of science, calm, warm, ironic. She teases both when they celebrate something as new that existed before. Historical references only from related work and the bibliography.

**Decision:** Iris = Mary stays. Theo gets `[pace=moderate]` as `speaker_prefix`. Rule for the performance version: when Theo is teased, he starts with an audible reaction ("Heh, …"). → R16.

---

## R16_final (2026-12-13)

**Goal:** final references with all recommendations, plus mastering.

**Change:**
- **New renderer defaults:**
  - `GAPS` quick 0.25 / normal 0.45 / beat 0.75 / long 1.0 / overlap −0.7 s
  - `cutoff_fade` 0.1 / 0.1 s
  - `reaction_delay_s` [0, 0.3]
  - `history_tempo` 0.85
  - `history_leading_assistant` on
  - The old scripts got their former values written in explicitly and stay reproducible (checked: R12 remixed gives an identical length, 0 characters).
- `speaker_prefix` `{"THEO": "[pace=moderate]"}`.
- **Mastering** (`renderer/master.py`):
  - loudness according to ITU-R BS.1770 (K-filter, absolute and relative gating), implemented in-house because ffmpeg was missing
  - gain to −16 LUFS, limiter with 5 ms look-ahead and 80 ms release at −1.5 dBFS sample peak, readjusted to within ±0.2 LU
  - placeholder intro and outro (soft pad, 3 s)
  - output: `episode.wav`
- Two final scripts:
  - `r16_final_chinchilla.json` (now `examples/chinchilla_duo.json`): performance version. The `cut_off` line continues past the cut-in, Theo reacts to teasing.
  - `r16_final_trio.json` (now `examples/batchnorm_trio.json`): Iris according to her profile, historical reference LeCun 1998 from the paper itself.
- Word check: a substitution now counts as **one** error. Before it counted as two, and a plural form ("landscapes") triggered a new take, 104 characters. Afterwards the trio was regenerated with the final rule (take 1 of line 12 stands, lines 13–16 new, 277 characters) so that reference and code match.

**Measurements:**
- Chinchilla: 14 lines, 1:33.1, all takes clean on the first attempt. Nora 2.51 / Theo **2.79** W/s (R12: 3.18). Master −22.0 → −16.1 LUFS.
- Trio: 16 lines, 1:27.7 (final), all takes valid under the final rule. Master −19.9 → −16.2 LUFS.
- The limiter acts on about 0.25 % of samples (tested on R13 v4).

**Characters:** 3,263 (2,986 + 277). Session afterwards: **26,211 / 50,000**.

**Listening verdict (2026-12-13):**
1. Overall impression of `episode.wav`: "not perfect, but pretty good".
2. Theo with `[pace=moderate]`: "sometimes this, sometimes that", i.e. mixed.
3. Interruption with a trailing clause ("… every single answer costs you"): real.
4. Theo's "Heh" reaction to teasing: "better".
5. Trio: "pretty good".
6. Loudness −16 LUFS: pleasant, not squashed.

**Decision:**
- The R16 values are the recommendation for the pipeline.
- `[pace=moderate]` for Theo stays the default but is a borderline case. Whether it works better per line (for instance only on longer lines) has not been tested.
- Mastering confirmed.
- The owner's overall conclusion: Voxtral is "pretty good, not perfect". The gap to NotebookLM remains (see recommendations, section 3).

---

## Recommendations

Status after R16 (2026-12-13). The owner's overall verdict on the final reference: "not perfect, but pretty good". The round in brackets supports each point. "Heard" means confirmed by the owner in a listening test. "Measured" means derived from measurements only.

### 1. Renderer defaults

All values are in `DEFAULTS` and `GAPS` in `renderer/render.py`. A script can override them under `"settings"`, the command line with `--set key=json`.

**Cast (heard, R06/R10/R12/R15)**

| Role | Voice | `voice_id` | Pan | Special |
|---|---|---|---|---|
| Nora | Sky (UK) | `voice_1786` | −0.3 (trio −0.35) | none |
| Theo | Hugo (UK) | `voice_3149` | +0.3 (trio +0.35) | `speaker_prefix: "[pace=moderate]"`. Listening verdict R16 mixed ("sometimes this, sometimes that"), borderline |
| Iris | Mary (UK) | `voice_1787` | 0 | none |

**Model and context**

| Setting | Value | Evidence |
|---|---|---|
| Model | `voxtral-mini-tts-3-0`, `response_format: wav` | |
| `expressiveness` | **do not set** | R03 (4.5 breaks), R09 (2.0 no gain) |
| `history_turns` | 4 previous lines | context is the strongest lever (R01–R03). 2 and 6 lines not tested |
| Context form | own lines as `assistant` with text, others as `user`, identical roles merged, ends with `user`, may start with `assistant` | docs, R04 |
| `history_tempo` | **0.85**: send the context audio slowed down. The model adopts the tempo almost 1:1 | measured R07 |

**Levels**

| Setting | Value |
|---|---|
| `target_db` / `reaction_db` | −22 dB / −28 dB |
| `max_gain_db` | 12. Takes that would need more gain are regenerated (below −34 or −40 dB) |

**Quality check per take (at most 3 takes)**
- Too long: over 2.2 × expected duration + 1 s (at 2.6 W/s).
- Too short: under 0.35 × expected duration. Stricter does not work; R05 showed that Hugo and Rob speak short lines at up to 5.8 W/s.
- Inner silence over 1.0 s.
- Back-transcription with `voxtral-mini-transcribe-3`, names as `context_bias`. Digit sequences count as one token, interjections are ignored, "gonna" = "going to", "%" = "percent".
  - **Rejection** at ≥ 2 word errors, **any invented word**, or 1 error at an error rate above 15 %. A substitution counts as one error.
  - Demonstrably catches: swallowed words (R04 line 3), gibberish at the start of a line (R05 line 11).

**Timing (heard, R13)**

| `gap` | Seconds | Use |
|---|---|---|
| `overlap` | −0.70 | only after `cut_off` |
| `quick` | 0.25 | |
| `normal` | 0.45 | |
| `beat` | 0.75 | |
| `long` | 1.00 | not tested |

- All pauses ±15 % randomness with a fixed seed.
- `cut_off`: the interrupted line fades out over 0.1 s, starting 0.1 s after the next line begins.
- Reactions: the end of the sentence is estimated from its share of the text, then moved to the nearest speech pause (≥ 0.12 s, at most 1 s away), plus a random 0 to 0.3 s.

**Mixing and mastering (R16, heard: pleasant, not squashed)**
- Stereo, room tone −58 dB.
- `episode.wav` = intro + dialogue + outro, at **−16 LUFS** (BS.1770), sample-peak ceiling −1.5 dBFS. Intro and outro are placeholders (`"intro": "placeholder"`); real files via a path.

**Operation**
- Cache per take: key = hash of model, voice, text, parameters, context audio and take number.
- Retries on 429/5xx with growing wait times (up to 60 s, 6 retries).
- Budget ledger `budget.json`.
- Cost: about **1,000 characters per minute of dialogue**. A 20-minute dialogue therefore needs about 20,000 to 22,000 characters including retakes. According to a review this costs $13 per million characters, so about $0.30 per episode (price not found in the official docs).

### 2. Rules for the performance version (pipeline step 6)

These rules are available as a ready-made English prompt in **`renderer/PERFORMANCE_PROMPT.md`**. Here are the reasons behind them.

**Text**
1. **Write spoken, not written language.** Short chunks, interjections ("No, no, but listen", "I mean", "you know"), repetitions ("way, way longer", "Fine, fine"), rhetorical questions ("Chinchilla? Seventy billion."). (R08 to R16, all takes clean. The owner prefers the performance version.)
2. **No one-word sentence with a full stop at the start of a line.** "So." caused 2.2 and 2.6 s of silence (R04, heard). With a comma it works: "So, …", "Okay, …", "Right, …". Short sentences later in the line are fine ("Classic.").
3. **Spell out numbers and years:** "two hundred eighty billion", "twenty twenty-two". (R05, heard: read naturally.)
4. **No ellipses "…"**: they cause pauses over 1 s (R01–R03). For hesitation, use a comma or `[uh]`.
5. **Line length:** at most about 35 words per line. Spread longer explanations over several lines or build in a reaction.
6. **Facts only from the paper.** Iris' historical references come from related work and the bibliography; general knowledge only with visible caution ("I think", "if I remember right").

**Emotion tags**

7. At most **one tag at the start of the line**, chosen by the *intention* of the line, not its surface. Theo wants to correct Nora → not `sarcastic` (R04, heard). Lines without a tag are allowed; the model also reads the context.
8. **Allowed** (R14 heard, R12/R16 with Sky and Hugo without failures):
   - Nora: excited, amused, playful, surprised, curious, skeptical, warm, happy. Use sparingly; some feel "over the top" (R14). With a tag she speaks measurably faster.
   - Theo: skeptical, amused, curious, playful, surprised, appreciative, reflective, excited. `sarcastic` only for real sarcasm; the line gets 0.8 s longer.
   - Iris: warm, amused, playful.
9. **Forbidden:**
   - `[emotion=confident]`: with context it produced gibberish at the start of the line in 3 of 3 takes (R05). In R14 it went well once; that is not enough to allow it.
   - Pace tags in the script, especially `[pace=slow]` (too slow, R01–R03). The renderer controls the tempo.
   - Invented tag values: according to the docs they are silently ignored.

**Sounds (R14, heard)**

10. **Laughter:** preferably as text "Ha," or "Heh," (costs 0 to 0.5 s). `[laugh]` at most about once every two minutes; it lasts 1.2 to 2.0 s and felt "a bit long" with Nora. `[chuckle]` is shorter (+0.4 to 0.5 s).
11. `[sigh]`, `[breath]`, `[um]`/`[uh]`: they work but cost +0.4 to 1.7 s. At most one per line and not in every other line. Nora's `[sigh]` can sound like a laugh.
12. **When Theo is teased, he reacts audibly:** his reply starts with "Heh, …" (R15, owner's request).

**Pauses and interplay (R13, heard)**

13. `gap`: `quick` for direct replies and fast back-and-forth (default). `normal` for a new thought or the answer to a real question. `beat` after a punchline, before a concession or a thinking moment. `overlap` only after `cut_off`. `long` for a change of section.
14. **`cut_off`:** the interrupted line must **continue past the cut-in point**, i.e. have a trailing clause that may be lost, without a final full stop ("… for way, way longer, because every single answer costs you"). The next line gets `overlap`. At most about once per minute.
15. **Reactions** (`reactions`): "Mm-hm.", "Ha.", "Huh.", "Right.". Only in lines with at least 3 sentences, at most one per line; `after_sentence` points at the end of a thought, never at the last sentence. Theo reacts to Nora's explanations, Nora to Theo's, Iris rarely.

**Characters (short version of the owner's profile)**
- **Nora:** pushes ahead, explains with enthusiasm and analogies. Speeds up when excited, then sums up briefly.
- **Theo:** short sentences, dry, understatement. Asks "Compared to what?", admits it when convinced, and reacts audibly to teasing.
- **Iris:** calm, warm, ironic. Tells where an idea comes from and teases both when they celebrate something old as new.
- They tease each other, but never at the expense of the other's knowledge.

**Examples**

| Bad | Good | Why |
|---|---|---|
| `[emotion=skeptical]So. They beat the baseline by zero point four.` | `[emotion=skeptical]So, they beat the baseline by zero point four.` | rule 2: silence after "So." (R04) |
| `[emotion=confident]But the headline survived.` | `But the headline survived.` | rule 9: gibberish (R05) |
| `[emotion=sarcastic]I was going to say it politely.` (Theo corrects) | `[emotion=playful]I was going to say it politely.` | rule 7: tag by intention (R04) |
| `It trains in 1.4T tokens…` | `…one point four trillion tokens.` | rules 3/4 |
| `you'd rather train a smaller one for longer.` + `cut_off` | `you'd rather train a smaller one for way, way longer, because every single answer costs you` + `cut_off` | rule 14 (R13/R16) |
| `[laugh] Did you just say cool? [laugh]` | `[emotion=playful]Did you just say cool?` → Theo: `[emotion=amused]Heh, don't make it weird.` | rules 10/12 |
| Gopher had two hundred eighty billion parameters and saw three hundred billion tokens while Chinchilla had seventy billion and saw one point four trillion. | No, no, but listen. Same compute budget. Gopher had two hundred eighty billion parameters. Chinchilla? Seventy billion, and [uh] one point four trillion tokens. | rule 1 (R08) |

### 3. Known weaknesses of Voxtral and how the renderer handles them

| Weakness | Frequency | Handling |
|---|---|---|
| HTTP 500 ("Service unavailable") | several times per session | retries with growing wait times. Every paid take is in the cache, so an interruption costs nothing |
| Long silence in the middle of a line | R03/R04, mainly after a one-word sentence | check "inner silence > 1 s" → new take. Performance rule 2 |
| Nearly silent takes (down to −80 dB) | occasionally, mainly reactions | level check → new take |
| Swallowed or broken words, voice break | R04 line 3 | back-transcription → new take |
| Gibberish at the start of a line | `confident` + context, 3/3 | back-transcription (invented words) → new take. Tag banned |
| Rushed speech, especially short lines (up to 5.8 W/s) | always | `history_tempo 0.85`, Theo `[pace=moderate]`. Short lines stay fast |
| First line without context is faster | always | open. Idea: a calm example context before line 1 (not tested) |
| Limited enthusiasm, especially with male voices | throughout (R05–R11) | voice choice (Hugo), performance version, reactions. **The gap to NotebookLM remains** because Voxtral generates line by line rather than the whole dialogue together |
| Sound tags lengthen lines considerably | always | performance rules 10/11 |
| Rare names only "acceptable" (Ioffe, Szegedy) | occasionally | accepted. `phoneme_hints` not tested (unreliable according to an online test) |
| Transcription has no word timestamps | always | reactions via sentence share plus pause detection |
| False alarms from the transcription (plural, "%") | rarely | normalisation; a substitution counts once |
| No style instruction (`instruction`), no `seed` | API status | style only via context, tags and text. A/B comparisons only with frozen takes |

### 4. Format extensions (compared to the brief)

- **Important for the pipeline:** a script from step 6 needs only `speakers` and `turns`. Theo's `[pace=moderate]` is a default (`speaker_prefix`); the renderer reads the name list for back-transcription from the script itself (proper names and acronyms) when `stt_terms` is missing. Added after R16. The old test scripts have `speaker_prefix: {}` set explicitly so that they stay reproducible.
- `gap` = pause **before** the line. Ignored for the first line.
- `reactions[].after_sentence` (1-based) or `at_fraction`.
- `meta` (`changes`, `listen` with `{t:N}`/`{t:N.K}`, `source`, `facts`) for reports and fact references.
- `settings` in the script; per speaker: `speaker_prefix`, `speaker_params`, `strip_tags_for`.
- CLI: `--voice SPK=id`, `--freeze RUN:SPK`, `--set key=json`, `--changes`.
- Tools: `renderer/tools/compare_reel.py` (line-by-line comparison reel), `renderer/tools/tag_matrix.py`; the `probe_*.py` scripts stayed in the tuning folder.

### 5. Open or untested

- Context length of 2 or 6 lines instead of 4.
- Curated reaction library versus reactions with context.
- `phoneme_hints`, abbreviations, formulas.
- Several takes per line with selection.
- Example context for line 1.
- `gap: long`.
- True peak instead of sample peak, MP3 export (ffmpeg missing).
- `[pace=moderate]` for Theo only on longer lines instead of globally (R16: mixed verdict).
