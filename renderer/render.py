"""Annotated script (JSON) -> dialog.wav, clips, lines.json, report.md."""
import base64
import json
import math
import random
import re
import shutil
from array import array
from pathlib import Path

from . import api
from .audio import (analyse, quiet_points, read_wav, resample, time_stretch, trim_and_level,
                    wav_bytes, write_wav)
from .store import Budget, TakeCache, sha256
from .master import join, master, placeholder_jingle
from .transcribe import Transcriber, word_errors

# R13: longer gaps (v1) and a deeper interruption (v3) were preferred
GAPS = {"overlap": -0.70, "quick": 0.25, "normal": 0.45, "beat": 0.75, "long": 1.00}

DEFAULTS = {
    "target_db": -22.0,          # speech loudness of every line
    "reaction_db": -28.0,        # reactions quieter
    "max_gain_db": 12.0,         # never amplify more; takes needing more are rejected
    "history_turns": 4,          # previous lines the model hears
    "history_leading_assistant": True,   # keep own line at the start of the history (R04)
    "takes": 3,                  # max takes per line
    "words_per_second": 2.6,     # plausibility of take duration
    "max_inner_silence_s": 1.0,
    "gap_jitter": 0.15,          # +-15 % random variation of gaps
    "lead_in_s": 0.4,
    "tail_s": 0.6,
    "cutoff_fade_after_s": 0.10,  # cut_off line fades this long after next line starts
    "cutoff_fade_s": 0.10,
    "reaction_snap_s": 1.0,      # snap reaction to a pause within this distance
    "reaction_delay_s": [0.0, 0.3],  # extra delay after the pause start: number or [min, max]
    "room_db": -58.0,
    "seed": 7,
    "params": {},                # extra TTS fields, e.g. {"expressiveness": 3}
    "gaps": {},                  # overrides of GAPS
    "min_duration_ratio": 0.35,  # take shorter than ratio x expected -> rejected (R05: 0.5
                                 # rejected complete fast takes; transcription finds the rest)
    "transcribe": True,          # back-transcribe takes (>= 3 words) and check missing words
    "stt_terms": None,           # context_bias terms (names); None = taken from the script
    "freeze": None,              # {"run": "R05_x", "speakers": ["NORA"]}: reuse those takes
    "tempo": 1.0,                # post-processing speed of every clip (0.9 = 10 % slower)
    "history_tempo": 0.85,       # speed of the context audio sent to the model (R07)
    "text_prefix": "",           # prepended to every main line, e.g. "[pace=moderate]"
    "strip_tags_for": [],        # speakers whose [..] tags are removed, e.g. ["THEO"]
    "speaker_params": {},        # per-speaker TTS fields, e.g. {"THEO": {"expressiveness": 2}}
    "speaker_prefix": {"THEO": "[pace=moderate]"},  # per-speaker text prefix (R15/R16)
    "master": True,              # write episode.wav: intro + dialogue + outro at target LUFS
    "target_lufs": -16.0,
    "ceiling_db": -1.5,
    "intro": "placeholder",      # path to a stereo WAV, "placeholder" or null
    "outro": "placeholder",
}


def clean_text(text):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", " ", text)).strip()


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", clean_text(text)) if s]


def proper_nouns(texts, limit=20):
    """Capitalised words that are not sentence starts, plus acronyms: transcription bias."""
    found = []
    for text in texts:
        words = re.findall(r"[\w'-]+|[.!?]", clean_text(text))
        start = True
        for w in words:
            if w in ".!?":
                start = True
                continue
            if not start and w[0].isupper() and w not in ("I", "I'm", "I've", "I'll", "I'd"):
                if w not in found:
                    found.append(w)
            start = False
    return found[:limit]


def fmt_t(seconds):
    tenths = int(round(seconds * 10))
    return f"{tenths // 600}:{(tenths % 600) / 10:04.1f}"


# ---------------------------------------------------------------- history
def build_history(previous, speaker, s):
    """Previous lines from `speaker`'s point of view as conversation_history.

    Own lines -> assistant (with text), others -> user. Consecutive same-role turns are
    merged. Ends with user; starts with user unless history_leading_assistant.
    Returns (history list or None, cache description of it).
    """
    turns = []
    for p in previous[-s["history_turns"]:]:
        role = "assistant" if p["speaker"] == speaker else "user"
        rate, samples = read_wav(p["raw"])
        if turns and turns[-1]["role"] == role:
            prev = turns[-1]
            prev["samples"].extend(resample(samples, rate, prev["rate"]))
            prev["text"] += " " + p["text"]
        else:
            turns.append({"role": role, "rate": rate, "samples": array("h", samples),
                          "text": p["text"]})
    if not s["history_leading_assistant"]:
        while turns and turns[0]["role"] != "user":
            turns.pop(0)
    while turns and turns[-1]["role"] != "user":
        turns.pop()
    history, desc = [], []
    for t in turns:
        audio = time_stretch(t["samples"], t["rate"], s["history_tempo"])
        b64 = base64.b64encode(wav_bytes(audio, t["rate"])).decode()
        entry = {"role": t["role"], "audio": {"data": b64}}
        d = {"role": t["role"], "audio": sha256(b64)}
        if t["role"] == "assistant":
            entry["text"] = d["text"] = t["text"]
        history.append(entry)
        desc.append(d)
    return (history or None), desc


# ---------------------------------------------------------------- takes
class Generator:
    def __init__(self, cache, budget, settings, rejected_dir, log, transcriber=None):
        self.cache, self.budget, self.s = cache, budget, settings
        self.rejected_dir, self.log = rejected_dir, log
        self.transcriber = transcriber
        self.new_chars = 0

    def check_words(self, text, raw):
        """Back-transcription: (problems, stt info) for lines with >= 3 words."""
        if not self.transcriber or len(clean_text(text).split()) < 3:
            return [], None
        heard = self.transcriber.text(raw, tuple(self.s["stt_terms"]))
        wer, missing, extra = word_errors(text, heard)
        stt = {"heard": heard, "wer": round(wer, 3), "missing": missing, "extra": extra}
        errors = max(len(missing), len(extra))  # a substitution counts once (R16)
        inserted = len(extra) > len(missing)  # words the script does not have (babble)
        if errors >= 2 or inserted or (errors and wer > 0.15):
            return [f"words missing/added (missing {missing}, added {extra}; "
                    f"heard: \"{heard}\")"], stt
        return [], stt

    def problems(self, text, info, rate, target_db):
        if info is None:
            return ["no speech found"]
        words = max(1, len(clean_text(text).split()))
        expected = words / self.s["words_per_second"]
        dur = info["duration_s"]
        out = []
        if dur > expected * 2.2 + 1.0:
            out.append(f"too long ({dur:.1f}s, expected ~{expected:.1f}s)")
        ratio = self.s["min_duration_ratio"] if words >= 3 else 0.35
        if dur < expected * ratio:
            out.append(f"too short ({dur:.1f}s, expected ~{expected:.1f}s)")
        if info["inner_silence_s"] > self.s["max_inner_silence_s"]:
            out.append(f"silence of {info['inner_silence_s']:.1f}s inside")
        min_level = target_db - self.s["max_gain_db"]
        if info["level_db"] < min_level:
            out.append(f"too quiet ({info['level_db']:.1f} dB < {min_level:.0f} dB)")
        return out

    def take(self, text, voice, history, hist_desc, n, params=None):
        params = self.s["params"] if params is None else params
        key = TakeCache.key({"model": api.TTS_MODEL, "voice": voice, "text": text,
                             "params": params, "history": hist_desc, "take": n})
        raw = self.cache.get(key)
        if raw is not None:
            return raw, key, True
        self.budget.check(len(text))
        raw = api.tts(text, voice, history, params, say=self.log)
        self.budget.add(len(text))
        self.new_chars += len(text)
        self.cache.put(key, raw, {"model": api.TTS_MODEL, "voice": voice, "text": text,
                                  "params": params, "history": hist_desc, "take": n})
        return raw, key, False

    def line(self, label, text, voice, history, hist_desc, target_db, params=None):
        """Generate takes until one passes the checks; return result dict."""
        attempts = []
        for n in range(1, self.s["takes"] + 1):
            raw, key, cached = self.take(text, voice, history, hist_desc, n, params)
            rate, samples = read_wav(raw)
            info = analyse(samples, rate)
            probs = self.problems(text, info, rate, target_db)
            stt = None
            if not probs:  # transcribe only takes that pass the cheap checks
                word_probs, stt = self.check_words(text, raw)
                probs += word_probs
            attempts.append({"take": n, "key": key, "cached": cached, "problems": probs,
                             "info": info, "raw": raw, "rate": rate, "samples": samples,
                             "stt": stt})
            tag = "cache" if cached else "new"
            if not probs:
                self.log(f"  {label}: ok (take {n}, {tag}, {info['duration_s']:.1f}s, "
                         f"{info['level_db']:.1f} dB)")
                break
            self.log(f"  {label}: take {n} ({tag}) rejected: {'; '.join(probs)}")
            write_wav(self.rejected_dir / f"{label}_take{n}.wav", samples, rate)
        chosen = attempts[-1]
        fallback = bool(chosen["problems"])
        if fallback:
            usable = [a for a in attempts if a["info"] is not None]
            if not usable:
                raise RuntimeError(f"{label}: no usable audio in {len(attempts)} takes")
            words = max(1, len(clean_text(text).split()))
            expected = words / self.s["words_per_second"]
            chosen = min(usable, key=lambda a: (
                any(p.startswith("too quiet") for p in a["problems"]), len(a["problems"]),
                abs(math.log(max(0.05, a["info"]["duration_s"]) / expected))))
            self.log(f"  {label}: all takes failed, using take {chosen['take']} "
                     f"({'; '.join(chosen['problems'])})")
        out, gain = trim_and_level(chosen["samples"], chosen["rate"], chosen["info"], target_db,
                                   self.s["max_gain_db"])
        return {"label": label, "raw": chosen["raw"], "rate": chosen["rate"], "samples": out,
                "gain_db": gain, "take": chosen["take"], "key": chosen["key"],
                "fallback": fallback, "level_db": chosen["info"]["level_db"],
                "duration_s": len(out) / chosen["rate"], "stt": chosen["stt"],
                "attempts": [{k: a[k] for k in ("take", "cached", "problems")} for a in attempts]}

    def frozen(self, label, key, text, target_db):
        """Reuse a take from an earlier run (no API call, no new checks)."""
        raw = self.cache.get(key)
        if raw is None:
            raise RuntimeError(f"{label}: frozen take {key[:12]} not in cache")
        rate, samples = read_wav(raw)
        info = analyse(samples, rate)
        out, gain = trim_and_level(samples, rate, info, target_db, self.s["max_gain_db"])
        _, stt = self.check_words(text, raw)
        self.log(f"  {label}: frozen take {key[:12]} ({info['duration_s']:.1f}s)")
        return {"label": label, "raw": raw, "rate": rate, "samples": out, "gain_db": gain,
                "take": "frozen", "key": key, "fallback": False, "stt": stt,
                "level_db": info["level_db"], "duration_s": len(out) / rate, "attempts": []}


# ---------------------------------------------------------------- mixing
class Mix:
    def __init__(self, rate):
        self.rate = rate
        self.events = []  # [start_s, samples, pan]

    def add(self, samples, start_s, pan):
        start_s = max(0.0, start_s)
        self.events.append([start_s, samples, pan])
        return start_s + len(samples) / self.rate

    def fade_out_after(self, index, cut_s, fade_s):
        start, samples, _ = self.events[index]
        keep = int((cut_s - start) * self.rate)
        if 0 < keep < len(samples):
            f = max(1, int(fade_s * self.rate))
            new = array("h", samples[:keep + f])
            for i in range(keep, len(new)):
                new[i] = int(new[i] * max(0.0, 1 - (i - keep) / f))
            self.events[index][1] = new
            return start + len(new) / self.rate
        return None

    def render(self, room_db, tail_s, seed):
        end = max(s + len(x) / self.rate for s, x, _ in self.events) + tail_s
        n = int(end * self.rate)
        left, right = [0.0] * n, [0.0] * n
        for start, samples, pan in self.events:
            s0 = int(start * self.rate)
            angle = (pan + 1) * math.pi / 4
            gl, gr = math.cos(angle) * math.sqrt(2), math.sin(angle) * math.sqrt(2)
            for i, v in enumerate(samples):
                left[s0 + i] += v * gl
                right[s0 + i] += v * gr
        if room_db is not None:
            rng = random.Random(seed)
            amp = 32768 * 10 ** (room_db / 20) * 6
            for buf in (left, right):
                lp = 0.0
                for i in range(n):
                    lp = 0.97 * lp + 0.03 * rng.gauss(0, 1)
                    buf[i] += lp * amp
        peak = max(1.0, max(map(abs, left)), max(map(abs, right)))
        scale = min(1.0, 32000 / peak)
        out = array("h", bytes(4 * n))
        out[0::2] = array("h", (int(v * scale) for v in left))
        out[1::2] = array("h", (int(v * scale) for v in right))
        return out


# ---------------------------------------------------------------- main
def render(script_path, run_name, session, root=None, allow_over=False, voices=None,
           freeze=None, changes=None, overrides=None):
    root = Path(root or Path.cwd())
    script = json.loads(Path(script_path).read_text(encoding="utf-8"))
    s = {**DEFAULTS, **script.get("settings", {})}
    s.update(overrides or {})
    if freeze:
        s["freeze"] = freeze
    if changes:
        script["meta"] = {"changes": [changes], "listen": []}
    gaps = {**GAPS, **s["gaps"]}
    speakers, turns = json.loads(json.dumps(script["speakers"])), script["turns"]
    if s["stt_terms"] is None:
        s["stt_terms"] = proper_nouns([t["text"] for t in turns])
    for spk, voice in (voices or {}).items():
        speakers[spk]["voice"] = voice
    frozen_keys = {}
    if s["freeze"]:
        src = json.loads((root / "runs" / s["freeze"]["run"] / "lines.json").read_text(
            encoding="utf-8"))
        for l in src["lines"]:
            if l["speaker"] in s["freeze"]["speakers"]:
                frozen_keys[str(l["n"])] = l["key"]
            for k, r in enumerate(l["reactions"], start=1):
                if r["speaker"] in s["freeze"]["speakers"]:
                    frozen_keys[f"{l['n']}.{k}"] = r["key"]

    run_dir = root / "runs" / run_name
    clips = run_dir / "clips"
    if clips.exists():
        shutil.rmtree(clips)  # derived files only; paid takes live in cache/
    (clips / "rejected").mkdir(parents=True)
    log_lines = []

    def log(msg):
        print(msg)
        log_lines.append(msg)

    budget = Budget(root / "budget.json", session, run_name, allow_over=allow_over)
    transcriber = Transcriber(root / "cache", log) if s["transcribe"] else None
    gen = Generator(TakeCache(root / "cache"), budget, s, clips / "rejected", log, transcriber)
    rng = random.Random(s["seed"])
    r_rng = random.Random(s["seed"] + 1)  # separate, so reactions do not shift the gaps
    total_chars = sum(len(t["text"]) + sum(len(r["text"]) for r in t.get("reactions", []))
                      for t in turns)
    log(f"== {run_name}: {len(turns)} turns, {total_chars} characters per full pass "
        f"(cache hits are free)")

    previous, lines, mix = [], [], None
    cursor, cut_index = s["lead_in_s"], None
    for i, turn in enumerate(turns, start=1):
        spk = turn["speaker"]
        voice, pan = speakers[spk]["voice"], speakers[spk].get("pan", 0.0)
        label = f"{i:02d}_{spk}"
        text = turn["text"]
        if spk in s["strip_tags_for"]:
            text = re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", text)).strip()
        text = s["text_prefix"] + s["speaker_prefix"].get(spk, "") + text
        params = {**s["params"], **s["speaker_params"].get(spk, {})}
        if str(i) in frozen_keys:
            desc = []
            res = gen.frozen(label, frozen_keys[str(i)], text, s["target_db"])
        else:
            history, desc = build_history(previous, spk, s) if previous else (None, [])
            res = gen.line(label, text, voice, history, desc, s["target_db"], params)
        previous.append({"speaker": spk, "text": clean_text(turn["text"]), "raw": res["raw"]})
        if mix is None:
            mix = Mix(res["rate"])
        samples = time_stretch(resample(res["samples"], res["rate"], mix.rate), mix.rate,
                               s["tempo"])
        write_wav(clips / f"{label}.wav", samples, mix.rate)

        gap_name = turn.get("gap", "normal")
        gap = 0.0 if i == 1 else gaps[gap_name] * rng.uniform(1 - s["gap_jitter"],
                                                                1 + s["gap_jitter"])
        start = cursor + gap
        if cut_index is not None:
            faded_end = mix.fade_out_after(cut_index, start + s["cutoff_fade_after_s"],
                                           s["cutoff_fade_s"])
            if faded_end is not None:
                lines[-1]["end"] = faded_end
                lines[-1]["faded"] = True
        index = len(mix.events)
        end = mix.add(samples, start, pan)
        entry = {"n": i, "label": label, "speaker": spk, "text": text,
                 "gap": gap_name if i > 1 else "-", "gap_s": round(gap, 3), "start": start,
                 "end": end, "history_roles": [d["role"] for d in desc], "voice": voice,
                 "words_per_s": round(len(clean_text(text).split()) / (len(samples) / mix.rate), 2),
                 **{k: res[k] for k in ("take", "key", "fallback", "level_db", "gain_db",
                                        "duration_s", "attempts", "stt")}, "reactions": []}

        spoken = sentences(turn["text"])
        pauses = quiet_points(samples, mix.rate)
        for k, r in enumerate(turn.get("reactions", []), start=1):
            who = r["speaker"]
            r_label = f"{label}_r{k}_{who}"
            try:
                if f"{i}.{k}" in frozen_keys:
                    rr = gen.frozen(r_label, frozen_keys[f"{i}.{k}"], r["text"],
                                    s["reaction_db"])
                else:
                    r_hist, r_desc = build_history(previous, who, s)
                    r_text = r["text"]
                    if who in s["strip_tags_for"]:
                        r_text = re.sub(r"\[[^\]]*\]", "", r_text).strip()
                    rr = gen.line(r_label, r_text, speakers[who]["voice"], r_hist, r_desc,
                                  s["reaction_db"],
                                  {**s["params"], **s["speaker_params"].get(who, {})})
            except (RuntimeError, api.ApiError) as err:
                log(f"  {r_label}: skipped ({err})")
                continue
            r_samples = time_stretch(resample(rr["samples"], rr["rate"], mix.rate), mix.rate,
                                     s["tempo"])
            write_wav(clips / f"{r_label}.wav", r_samples, mix.rate)
            dur = len(samples) / mix.rate
            if "after_sentence" in r:
                n_s = min(r["after_sentence"], len(spoken))
                frac = len(" ".join(spoken[:n_s])) / max(1, len(" ".join(spoken)))
            else:
                frac = r.get("at_fraction", 0.5)
            est = dur * frac
            near = [p for p in pauses if abs(p - est) <= s["reaction_snap_s"]]
            delay = s["reaction_delay_s"]
            delay = r_rng.uniform(*delay) if isinstance(delay, list) else delay
            at = (min(near, key=lambda p: abs(p - est)) if near else est) + delay
            mix.add(r_samples, start + at, speakers[who].get("pan", 0.0))
            entry["reactions"].append({
                "label": r_label, "speaker": who, "text": r["text"], "at": start + at,
                "estimate_s": round(est, 2), "snapped": bool(near),
                **{k2: rr[k2] for k2 in ("take", "key", "fallback", "level_db", "gain_db",
                                         "duration_s", "attempts", "stt")}})
        lines.append(entry)
        cut_index = index if turn.get("cut_off") else None
        cursor = end

    stereo = mix.render(s["room_db"], s["tail_s"], s["seed"])
    write_wav(run_dir / "dialog.wav", stereo, mix.rate, channels=2)
    master_stats = None
    if s["master"]:
        parts = []
        for which in ("intro", "outro"):
            src = s[which]
            if src == "placeholder":
                parts.append(placeholder_jingle(mix.rate))
            elif src:
                r_, mono = read_wav(Path(src).read_bytes())
                mono = resample(mono, r_, mix.rate)
                st = array("h", bytes(4 * len(mono)))
                st[0::2] = mono
                st[1::2] = mono
                parts.append(st)
            else:
                parts.append(None)
        episode = join([p for p in (parts[0], stereo, parts[1]) if p is not None], mix.rate)
        episode, master_stats = master(episode, mix.rate, s["target_lufs"], s["ceiling_db"])
        write_wav(run_dir / "episode.wav", episode, mix.rate, channels=2)
        log(f"  wrote episode.wav: {master_stats['lufs_before']} LUFS -> "
            f"{master_stats['lufs_after']} LUFS, peak {master_stats['peak_db']} dBFS")
    total = len(stereo) / 2 / mix.rate
    for spk in speakers:  # all main lines of one speaker in a row, 0.7 s apart
        reel, silence = array("h"), array("h", bytes(2 * int(0.7 * mix.rate)))
        for l in lines:
            if l["speaker"] == spk:
                reel.extend(read_wav((clips / f"{l['label']}.wav").read_bytes())[1])
                reel.extend(silence)
        if reel:
            write_wav(run_dir / f"reel_{spk}.wav", reel, mix.rate)
    if transcriber:
        log(f"  transcribed audio: {transcriber.audio_seconds:.0f} s (model {transcriber.model})")
    log(f"  wrote dialog.wav ({fmt_t(total)}), new characters this run: {gen.new_chars}, "
        f"session total: {budget.session_chars}")
    (run_dir / "lines.json").write_text(json.dumps(
        {"script": str(script_path), "settings": s, "lines": lines}, indent=1,
        ensure_ascii=False), encoding="utf-8")
    write_report(run_dir, run_name, script, s, lines, total, gen.new_chars, budget, log_lines)
    return lines


# ---------------------------------------------------------------- report
def write_report(run_dir, run_name, script, s, lines, total, new_chars, budget, log_lines):
    meta = script.get("meta", {})
    times = {str(l["n"]): l["start"] for l in lines}
    for l in lines:
        for k, r in enumerate(l["reactions"], start=1):
            times[f"{l['n']}.{k}"] = r["at"]

    def sub(text):
        return re.sub(r"\{t:([\d.]+)\}", lambda m: fmt_t(times.get(m.group(1), 0.0)), text)

    out = [f"# {run_name}", ""]
    out += ["## What changed", ""] + [f"- {sub(x)}" for x in meta.get("changes", [])]
    out += ["", "## What to listen for", ""]
    out += [f"{k}. {sub(x)}" for k, x in enumerate(meta.get("listen", []), start=1)]

    def wer(item):
        return "-" if not item.get("stt") else f"{item['stt']['wer']:.2f}"

    flags = []
    for l in lines:
        for item in [l] + l["reactions"]:
            rej = [a for a in item["attempts"] if a["problems"]]
            if item["fallback"]:
                flags.append(f"- **{item['label']}** ({fmt_t(l['start'])}): all takes "
                             f"failed, fallback take {item['take']}")
            elif rej:
                why = "; ".join(f"Take {a['take']}: {', '.join(a['problems'])}" for a in rej)
                flags.append(f"- {item['label']} ({fmt_t(l['start'])}): {why}")
            stt = item.get("stt")
            if stt and (stt["missing"] or stt["extra"]):
                flags.append(f"- {item['label']} ({fmt_t(l['start'])}): transcript differs "
                             f"(missing: {stt['missing']}, heard: {stt['extra']}): "
                             f"\"{stt['heard']}\"")
    out += ["", "## Automatic flags", ""] + (flags or ["- none"])

    out += ["", "## Lines", "",
            "| # | Speaker | Start | Duration | W/s | Gap | Take | Raw level | Context | WER | Text |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for l in lines:
        hist = "/".join(r[0].upper() for r in l["history_roles"]) or "-"
        faded = " (faded)" if l.get("faded") else ""
        out.append(f"| {l['n']} | {l['speaker']} | {fmt_t(l['start'])} | "
                   f"{l['duration_s']:.1f}s{faded} | {l.get('words_per_s', 0):.1f} | "
                   f"{l['gap']} {l['gap_s']:+.2f}s | "
                   f"{l['take']} | {l['level_db']:.1f} dB | {hist} | {wer(l)} | {l['text']} |")
        for r in l["reactions"]:
            where = "pause" if r["snapped"] else "estimate"
            out.append(f"| ↳ | {r['speaker']} | {fmt_t(r['at'])} | {r['duration_s']:.1f}s | | "
                       f"{where} (est. +{r['estimate_s']:.1f}s) | {r['take']} | "
                       f"{r['level_db']:.1f} dB | | {wer(r)} | {r['text']} |")

    rates = {}
    for l in lines:
        w = len(clean_text(l["text"]).split())
        d = w / l["words_per_s"] if l.get("words_per_s") else 0
        rates.setdefault(l["speaker"], [0, 0.0])
        rates[l["speaker"]][0] += w
        rates[l["speaker"]][1] += d
    out += ["", "## Speaking rate", ""] + [
        f"- {spk}: {w / d:.2f} words/s ({w} words in {d:.1f} s of pure speech)"
        for spk, (w, d) in rates.items() if d]
    out += ["", "## Budget", "",
            f"- New TTS characters in this run: **{new_chars}**",
            f"- This round in total (all runs): {budget.run_chars}",
            f"- Session {budget.session}: **{budget.session_chars} / {budget.limit}**",
            "", f"Total length: {fmt_t(total)}", "",
            "## Settings", "", "```json",
            json.dumps({k: v for k, v in s.items()}, indent=1, ensure_ascii=False), "```",
            "", "## Log", "", "```"] + log_lines + ["```", ""]
    (run_dir / "report.md").write_text("\n".join(out), encoding="utf-8")
