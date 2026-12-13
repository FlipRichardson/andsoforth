# Handover: voicing with Voxtral TTS 3 (status 2026-12-13)

Response to the brief "Test and optimise voicing for 'and so on and so forth'" (`docs/voxtral-tuning-brief.md`). Details and evidence are in `docs/tuning-log.md` (13 rounds, R04 to R16, each with hypothesis, measurements, listening verdict and decision).

## Result in one sentence

The renderer is finished and ready for production. The owner's listening verdict on the final reference: "not perfect, but pretty good". The remaining gap to NotebookLM comes mostly from Voxtral generating every line separately, less from the settings.

## Deliverables

| The brief asked for | Where |
|---|---|
| Renderer module | `renderer/` (guide: `renderer/README.md`). Call: `py -m renderer script.json --run NAME` → `runs/NAME/episode.wav` |
| Tuning log | `docs/tuning-log.md` |
| Defaults, performance rules, weaknesses | `docs/tuning-log.md` → "Recommendations" |
| Prompt for pipeline step 6 | `renderer/PERFORMANCE_PROMPT.md` (with characters, JSON format, good/bad examples) |
| Final references | `runs/R16_final/chinchilla/episode.wav` (duo), `runs/R16_final/trio/episode.wav` (with Iris); not in this repo, scripts in `examples/` |

## Decisions that differ from the brief (approved by the owner after listening)

- **New cast:** Nora = **Sky** (`voice_1786`, UK), Theo = **Hugo** (`voice_3149`, UK), Iris = **Mary** (`voice_1787`, UK, as in the brief). Rob was too flat. All 6 English male voices and all 5 female voices were heard.
- **Extended format:** new `meta`, `settings` and `reactions[].after_sentence`. `gap` means the pause *before* the line. A script from step 6 still needs only `speakers` and `turns`.

## Key findings

1. **Context tempo controls speaking tempo:** if the context audio is sent slowed down (85 %), the model speaks almost that much slower, and naturally so. This is the most effective lever against "too fast".
2. **Back-transcription** (`voxtral-mini-transcribe-3`) automatically catches swallowed words and gibberish. Since R08 almost all takes passed on the first attempt.
3. **The performance version matters:** write spoken language (interjections, short chunks), spell out numbers, no "So." at the start of a line (causes 2 s of silence), no `[emotion=confident]` (caused gibberish).
4. **Timing:** pauses quick 0.25 / normal 0.45 / beat 0.75 s. An interruption only sounds real if the interrupted line has text beyond the point where the other speaker comes in.
5. **Limits:** enthusiasm stays limited, especially with male voices. Short lines stay fast. Transcription has no word timestamps. HTTP 500 happens often but is handled.

## Cost

About 1,000 TTS characters per minute of dialogue. A 20-minute episode therefore needs about 20,000 to 22,000 characters including retakes. According to a review, the price is $13 per million characters (not found in the official docs), so about $0.30 per episode. The tuning session used 26,211 characters.

## Open or untested

- Context length of 2 or 6 lines instead of 4.
- Curated reaction library versus generated reactions.
- `phoneme_hints`.
- A calm example context for the first line (otherwise it stays too fast).
- `[pace=moderate]` for Theo only on longer lines (overall verdict mixed).
- Real intro/outro jingles (currently placeholders).
- MP3 export and true peak: ffmpeg was not installed on the Windows machine.

## What the pipeline has to do

1. **Step 6:** let Mistral annotate the script with `renderer/PERFORMANCE_PROMPT.md`, as JSON with `speakers` and `turns`.
2. **Render:** call `render(script.json, run_name, session)` or `py -m renderer`. The key comes from `MISTRAL_API_KEY` or `.env`.
3. The renderer returns `episode.wav` (−16 LUFS, stereo, WAV) and a `report.md` with flags.
4. **For RSS:** MP3 export is still missing (plan for ffmpeg).
