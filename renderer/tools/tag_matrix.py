"""R14: same sentence, same context, different emotion tags and sound tags.

One take per variant, no retakes: failures are the point. Output in runs/R14_tags_laute/:
clips/<SPEAKER>_<variant>.wav, reel_<SPEAKER>.wav (all variants in a row), report.md.

    py renderer/tools/tag_matrix.py
"""
import json
import sys
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # repo root
sys.path.insert(0, str(ROOT))

from renderer.audio import analyse, read_wav, trim_and_level, write_wav  # noqa: E402
from renderer.render import (DEFAULTS, Generator, build_history, clean_text,  # noqa: E402
                             fmt_t)
from renderer.store import Budget, TakeCache  # noqa: E402
from renderer.transcribe import Transcriber  # noqa: E402
from renderer.__main__ import current_session  # noqa: E402

CONTEXT_RUN = ROOT / "runs" / "R12_nora_sky" / "lottery_ticket"
OUT = ROOT / "runs" / "R14_tags_laute"
VOICES = {"NORA": "voice_1786", "THEO": "voice_3149"}

THEO_LINE = "Okay, that's actually a pretty good point."
NORA_LINE = "Yes! That's exactly what got me."
TESTS = {
    # speaker: (number of context lines before the target, sentence, variants)
    "THEO": (5, THEO_LINE, [
        ("kein_tag", THEO_LINE),
        *[(e, f"[emotion={e}]{THEO_LINE}") for e in
          ("skeptical", "amused", "sarcastic", "surprised", "appreciative", "excited",
           "reflective", "confident")],
        ("text_ha", "Ha, okay, that's actually a pretty good point."),
        ("laugh", f"[laugh] {THEO_LINE}"),
        ("chuckle", f"[chuckle] {THEO_LINE}"),
        ("sigh", f"[sigh] {THEO_LINE}"),
        ("breath", f"[breath] {THEO_LINE}"),
        ("um", "Okay, [um] that's actually a pretty good point."),
    ]),
    "NORA": (4, NORA_LINE, [
        ("kein_tag", NORA_LINE),
        *[(e, f"[emotion={e}]{NORA_LINE}") for e in
          ("excited", "amused", "playful", "surprised", "warm", "happy", "proud",
           "confident")],
        ("text_ha", "Ha, yes! That's exactly what got me."),
        ("laugh", f"[laugh] {NORA_LINE}"),
        ("chuckle", f"[chuckle] {NORA_LINE}"),
        ("sigh", f"[sigh] {NORA_LINE}"),
        ("breath", f"[breath] {NORA_LINE}"),
        ("um", "Yes! That's, [um], exactly what got me."),
    ]),
}


def main():
    data = json.loads((CONTEXT_RUN / "lines.json").read_text(encoding="utf-8"))
    s = {**DEFAULTS, **data["settings"], "freeze": None}
    cache = TakeCache(ROOT / "cache")
    lines = data["lines"]
    budget = Budget(ROOT / "budget.json", current_session(str(ROOT / "budget.json")),
                    "R14_tags_laute")
    tr = Transcriber(ROOT / "cache")
    gen = Generator(cache, budget, s, OUT / "clips" / "rejected", print, tr)
    rows = []
    for spk, (n_ctx, base, variants) in TESTS.items():
        previous = [{"speaker": l["speaker"], "text": clean_text(l["text"]),
                     "raw": cache.get(l["key"])} for l in lines[:n_ctx]]
        hist, desc = build_history(previous, spk, s)
        reel, rate = array("h"), None
        for name, text in variants:
            raw, key, cached = gen.take(text, VOICES[spk], hist, desc, 1)
            rate, samples = read_wav(raw)
            info = analyse(samples, rate)
            probs = gen.problems(text, info, rate, s["target_db"])
            word_probs, stt = gen.check_words(text, raw)
            clip, _ = trim_and_level(samples, rate, info, s["target_db"], s["max_gain_db"])
            write_wav(OUT / "clips" / f"{spk}_{name}.wav", clip, rate)
            at = len(reel) / rate
            reel.extend(clip)
            reel.extend(array("h", bytes(2 * int(0.8 * rate))))
            rows.append({"speaker": spk, "variant": name, "text": text, "at": fmt_t(at),
                         "dur": info["duration_s"], "level": info["level_db"],
                         "silence": info["inner_silence_s"],
                         "problems": probs + word_probs,
                         "heard": stt["heard"] if stt else ""})
            print(f"{spk} {name:13s} {info['duration_s']:4.1f}s {'; '.join(probs + word_probs)}")
        write_wav(OUT / f"reel_{spk}.wav", reel, rate)
    (OUT / "matrix.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False),
                                     encoding="utf-8")
    print("new characters:", gen.new_chars, "session:", budget.session_chars)


if __name__ == "__main__":
    main()
