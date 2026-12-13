"""Side-by-side reel: each line of one speaker in several runs, back to back.

    py renderer/tools/compare_reel.py SPEAKER OUT.wav NAME=run_dir [NAME=run_dir ...]

Order per line follows the arguments; 0.5 s between versions, 1.5 s between lines.
Writes OUT.wav and OUT.md (timestamp table).
"""
import json
import sys
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # repo root
sys.path.insert(0, str(ROOT))

from renderer.audio import read_wav, write_wav  # noqa: E402
from renderer.render import clean_text, fmt_t  # noqa: E402


def main():
    speaker, out = sys.argv[1], Path(sys.argv[2])
    runs = [a.split("=", 1) for a in sys.argv[3:]]
    data = {name: json.loads((ROOT / d / "lines.json").read_text(encoding="utf-8"))
            for name, d in runs}
    first = data[runs[0][0]]["lines"]
    items = []  # (label, text) of the speaker's lines and reactions
    for l in first:
        if l["speaker"] == speaker:
            items.append((l["label"], l["text"]))
        for r in l["reactions"]:
            if r["speaker"] == speaker:
                items.append((r["label"], r["text"]))
    rate, reel, rows = None, array("h"), []
    for label, text in items:
        row = [label, clean_text(text)]
        for name, d in runs:
            r, samples = read_wav((ROOT / d / "clips" / f"{label}.wav").read_bytes())
            rate = rate or r
            row.append(fmt_t(len(reel) / rate))
            reel.extend(samples)
            reel.extend(array("h", bytes(2 * int(0.5 * rate))))
        reel.extend(array("h", bytes(2 * int(1.0 * rate))))
        rows.append(row)
    write_wav(out, reel, rate)
    md = [f"# Comparison {speaker}: {out.name}", "",
          "| Line | Text | " + " | ".join(n for n, _ in runs) + " |",
          "|---|---|" + "---|" * len(runs)]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    out.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
