# Brief: test and optimise voicing for "and so on and so forth"

*Historical document: this was the brief for the tuning work. The results, including a changed cast (Sky, Hugo, Mary), are in `voxtral-handover.md` and `tuning-log.md`.*

## Goal

A podcast dialogue with two (sometimes three) hosts should sound as natural as possible with **Voxtral TTS 3** from Mistral: lively intonation, believable timing, short reactions, no glitches.

At the end of this work there should be:

1. **A renderer module** (`renderer/`) that turns an annotated script (JSON, format below) into a finished audio file, including quality checks, retries, a cache and mixing.
2. **`TUNING_LOG.md`**: every test round with hypothesis, change, measurements, listening verdict and decision.
3. **Recommended defaults** (pauses, levels, context length, tag use) and **rules for the performance version**. These are the rules Mistral will later follow when annotating the script in pipeline step 6. This part is especially important.

Not part of this work: the rest of the pipeline (PDF, writing the script, RSS). Kokoro has been dropped. No other paid TTS providers. Do not change voices without asking.

## Most important constraint: you cannot hear

The human is the measuring instrument for sound quality. You deliver everything that can be measured and make listening as efficient as possible for him:

- Every round lives in its own folder `runs/RNN_shortname/` with `dialog.wav`, numbered single clips (`clips/NN_SPEAKER.wav`), rejected takes (`clips/rejected/`) and `report.md`.
- `report.md` starts with **"What changed"** and **"What to listen for"**, with concrete line numbers and timestamps.
- Change **one** thing per round where possible. For A/B comparisons, produce both versions with identical text and, where possible, the same takes.
- At the end of each round, ask for a short listening verdict with specific questions, e.g. "Does Theo sound livelier in line 5 in version A or B?". Record the verdict in `TUNING_LOG.md`.

## Rules

- The API key is in the environment variable `MISTRAL_API_KEY` or in `.env`. **Never print, log or commit it.** `.env` belongs in `.gitignore`.
- **Budget:** at most about 50,000 characters of TTS input per session without asking. Keep count and put the total in every report. Beyond that, only after asking.
- Voxtral 3 is a public preview and HTTP 500 errors are common. So: retries with growing wait times, and **cache every generated line** (key = hash of text, voice, parameters and context). An interruption must never cost takes that were already paid for.
- Follow Mistral's current documentation (links below). If something does not work as described, note it in the log.

## What was known before (listening tests so far)

- **Cast:** Nora = Margaret (`voice_447`, US), Theo = Rob (`voice_485`, US), Iris = Mary (`voice_1787`, UK). Guests: James (`voice_3150`), Sheila (`voice_478`), Sky (`voice_1786`).
- **Conversation context clearly wins:** every line gets the last lines via `conversation_history`. Own lines go in as `assistant` with text, all others as `user`. Consecutive identical roles are merged, and the history starts and ends with `user`.
- **Do not set `expressiveness`:** at 4.5 Theo laughed strangely and his voice broke. Mistral's default was best.
- **Ellipses** produce pauses of over a second. **`[pace=slow]`** makes Theo too slow. **`[chuckle]`** lasts about 1.5 seconds. Better a short "Ha" in the text.
- **Frequent bad takes:** long silence in the middle of a line, far too long (once 10.7 s instead of about 3.5 s) or nearly silent (−75 dB). The quality check in the prototype catches these: duration relative to the text, longest inner silence over 1 s, level below −45 dB, at most 3 attempts.
- **Levels:** trim silence at the edges, bring every line to −22 dB, reactions to −28 dB, never amplify by more than +12 dB. A bug with +47 dB gain had produced noise earlier.
- **Open problem:** Theo (Rob) still sounds somewhat flat. Nora is better.
- **Prototype:** `voxtral_test_v3.py` already contains all of this and is your starting point.

## The hosts (for emotion and wording)

- **Nora, the tinkerer:** former experimental physicist who builds ML systems. Excited by elegant mechanisms. Speeds up and goes into detail when excited, then sums up briefly.
- **Theo, the skeptic:** former industry data scientist. Short sentences, dry humour, understatement. Asks "Compared to what?" and admits it when he is convinced.
- They know each other from their PhDs, tease each other, respect each other. Tone: relaxed and playful, never silly.

## Script format (renderer input)

```json
{
  "speakers": {"NORA": {"voice": "voice_447", "pan": -0.3},
               "THEO": {"voice": "voice_485", "pan": 0.3}},
  "turns": [
    {"speaker": "THEO", "text": "[emotion=skeptical]So. They beat the baseline by zero point four.",
     "gap": "normal"},
    {"speaker": "NORA", "text": "Which, okay, before you say it,", "gap": "quick", "cut_off": true},
    {"speaker": "NORA", "text": "...", "gap": "normal",
     "reactions": [{"speaker": "THEO", "text": "Mm-hm.", "after_sentence": 2}]}
  ]
}
```

- `gap` is one of `overlap`, `quick`, `normal`, `beat`, `long`. The code sets the milliseconds, with some randomness.
- `cut_off: true` means the next line comes in over the end of this one, and this line fades out.
- `reactions` are short interjections by another speaker, mixed in quietly.
- You may extend the format if a test shows something is missing. Document it in the log.

## Test plan (suggestion, order can change)

1. **Foundation:** turn the prototype into a module: cache, retries, quality check, report. Regenerate the round-3 standard version to confirm the baseline.
2. **Realistic test material:** the current dialogue is short and full of punchlines. Write a 2 to 3 minute section that sounds like a real episode: cold open, an explanation with an analogy, a critical question, reactions, a point of disagreement. Use a real, well-known paper. From then on this section is the fixed reference text for all comparisons.
3. **A livelier Theo:** test these approaches separately:
   - more emotional wording in the text
   - emotion tags per line versus none at all
   - context length (2, 4 or 6 lines)
   - several takes per line, picking the best one
4. **Automatic text check:** transcribe every take back with Mistral's transcription (Voxtral Transcribe 3) and compare it with the script. This finds mispronounced or swallowed words. If the transcription returns word timestamps (check the docs), they can also be used to measure real pauses and place reactions precisely.
5. **Reactions:** generated-with-context reactions versus a pre-produced, curated library. Also placement: by silence detection or by word timestamps.
6. **Timing:** fine-tune the values for `quick`, `normal` and `beat` as well as overlaps and interruptions.
7. **Tags and sounds:** which emotions work well with Rob and Margaret, and which break? And sounds like `[laugh]`, `[sigh]`, `[breath]`: when they help and when they hurt.
8. **Pronunciation:** test `phoneme_hints` for technical terms. Check how numbers, abbreviations and formulas are read.
9. **Mixing:** stereo width, room tone, loudness to −16 LUFS (ffmpeg, if installed), placeholders for intro and outro.

Before the first API call, present a plan for the first 2 to 3 rounds and wait for approval.

## Result for the pipeline

At the end, summarise in `TUNING_LOG.md` under **"Recommendations"**:

- the renderer's defaults
- **rules for the performance version**, which will later go to Mistral as a prompt: when to use which tag, which `gap` category, where reactions belong, what is forbidden, with good and bad examples
- known weaknesses of Voxtral and how the renderer deals with them

## Links

- Speech generation: https://docs.mistral.ai/studio/audio/text-to-speech/generate-speech
- Voices: https://docs.mistral.ai/studio/audio/text-to-speech/voices
- Emotion and pace tags: https://docs.mistral.ai/studio/audio/text-to-speech/emotion-tags
- Audio overview (incl. transcription): https://docs.mistral.ai/studio/audio
