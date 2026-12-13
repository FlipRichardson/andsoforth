# renderer

Turns an annotated podcast script (JSON) into a finished audio file with Voxtral TTS 3. Python standard library only (3.9+).

```powershell
py -m renderer examples/chinchilla_duo.json --run R16_final/chinchilla
```

The API key comes from `MISTRAL_API_KEY` or `.env` and is never printed.

## Output (`runs/<run>/`)

| File | Content |
|---|---|
| `episode.wav` | intro + dialogue + outro, mastered to −16 LUFS (the final product) |
| `dialog.wav` | dialogue mix without mastering |
| `clips/NN_SPEAKER.wav` | every line on its own; `clips/rejected/` holds rejected takes |
| `reel_<SPEAKER>.wav` | all lines of one speaker in a row |
| `lines.json` | measurements, cache keys and transcripts per line |
| `report.md` | report with listening hints, flags, speaking rate, budget |

## What happens per line

1. **Context:** the last 4 lines, the speaker's own as `assistant` (with text), the others as `user`, sent as audio slowed to 85 %.
2. **Get a take:** first from `cache/tts/`, otherwise from the API, retrying on 429/5xx. Every paid take is stored immediately and counted in `budget.json`.
3. **Check:** duration, inner silence, level, back-transcription (missing or invented words). If a take fails, a new one is generated, at most 3. After that the least bad one wins.
4. **Prepare:** trim the edges, level to −22 dB (reactions −28 dB, at most +12 dB gain).
5. **Mix:** pauses by `gap`, interruptions (`cut_off`), reactions in speech pauses, stereo, room tone, mastering.

An interruption costs nothing: on the next start, all paid takes come from the cache.

## Script format

See `PERFORMANCE_PROMPT.md` (this is how pipeline step 6 produces scripts) and the examples in `examples/`. Settings can be overridden in the script under `"settings"` or with `--set key=json`. The defaults and the reasons for them are in `DEFAULTS` (`render.py`) and in `docs/tuning-log.md` → "Recommendations".

## Tools for comparisons

- `--voice THEO=voice_…`: swap a voice
- `--freeze RUN:NORA`: reuse Nora's takes from an earlier run (A/B with an identical partner)
- `renderer/tools/compare_reel.py`: every line in several versions back to back
- `renderer/tools/tag_matrix.py`: the same sentence with different tags
