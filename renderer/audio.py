"""WAV I/O, analysis, trimming and levelling (stdlib only)."""
import io
import math
import struct
import sys
import wave
from array import array


def read_wav(raw):
    """WAV bytes (int16 or float32, any channels) -> (rate, mono int16 array)."""
    if raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise ValueError("not a WAV file")
    pos, fmt, data = 12, None, None
    while pos + 8 <= len(raw):
        cid, size = raw[pos:pos + 4], struct.unpack("<I", raw[pos + 4:pos + 8])[0]
        body = raw[pos + 8:pos + 8 + size] if size != 0xFFFFFFFF else raw[pos + 8:]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", body[:16])
        elif cid == b"data":
            data = body
            break
        pos += 8 + size + (size & 1)
    if fmt is None or data is None:
        raise ValueError("WAV without fmt/data chunk")
    code, channels, rate, _, _, bits = fmt
    if code == 3 or (code == 0xFFFE and bits == 32):
        floats = array("f")
        floats.frombytes(data[:len(data) // 4 * 4])
        if sys.byteorder == "big":
            floats.byteswap()
        ints = array("h", (max(-32768, min(32767, int(s * 32767))) for s in floats))
    elif bits == 16:
        ints = array("h")
        ints.frombytes(data[:len(data) // 2 * 2])
        if sys.byteorder == "big":
            ints.byteswap()
    else:
        raise ValueError(f"unsupported WAV format: code {code}, {bits} bit")
    if channels > 1:
        ints = array("h", (sum(ints[i:i + channels]) // channels
                           for i in range(0, len(ints) - channels + 1, channels)))
    return rate, ints


def wav_bytes(samples, rate, channels=1):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())
    return buf.getvalue()


def write_wav(path, samples, rate, channels=1):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(wav_bytes(samples, rate, channels))


def resample(samples, src, dst):
    if src == dst:
        return samples
    n = int(len(samples) * dst / src)
    return array("h", (samples[min(len(samples) - 1, int(i * src / dst))] for i in range(n)))


def frame_db(samples, rate, frame_ms=20):
    frame = max(1, int(rate * frame_ms / 1000))
    out = []
    for i in range(0, len(samples) - frame + 1, frame):
        chunk = samples[i:i + frame]
        rms = math.sqrt(sum(s * s for s in chunk) / frame) / 32768
        out.append(20 * math.log10(rms + 1e-9))
    return out, frame


def analyse(samples, rate):
    """Speech region (samples), speech loudness (dB), longest inner silence (s)."""
    dbs, frame = frame_db(samples, rate)
    if not dbs:
        return None
    floor = max(dbs) - 40
    voiced = [d > floor for d in dbs]
    if not any(voiced):
        return None
    first = voiced.index(True)
    last = len(voiced) - 1 - voiced[::-1].index(True)
    longest, run = 0, 0
    for v in voiced[first:last + 1]:
        run = 0 if v else run + 1
        longest = max(longest, run)
    speech = [d for d, v in zip(dbs, voiced) if v]
    level = 10 * math.log10(sum(10 ** (d / 10) for d in speech) / len(speech))
    return {"start": first * frame, "end": (last + 1) * frame, "level_db": level,
            "inner_silence_s": longest * frame / rate,
            "duration_s": (last + 1 - first) * frame / rate}


def trim_and_level(samples, rate, info, target_db, max_gain_db, pad_s=0.03):
    """Cut edge silence, bring speech to target_db (gain capped), short fades."""
    pad = int(pad_s * rate)
    a, b = max(0, info["start"] - pad), min(len(samples), info["end"] + pad)
    gain_db = min(max_gain_db, target_db - info["level_db"])
    gain = 10 ** (gain_db / 20)
    out = array("h", (max(-32768, min(32767, int(s * gain))) for s in samples[a:b]))
    fade = min(len(out) // 2, int(0.008 * rate))
    for i in range(fade):
        out[i] = int(out[i] * i / fade)
        out[-1 - i] = int(out[-1 - i] * i / fade)
    return out, gain_db


def quiet_points(samples, rate, min_pause_s=0.12):
    """Times (s) shortly after the start of each pause >= min_pause_s inside the line."""
    dbs, frame = frame_db(samples, rate)
    if not dbs:
        return []
    floor = max(dbs) - 32
    points, run = [], 0
    for idx, d in enumerate(dbs):
        if d < floor:
            run += 1
        else:
            if run * frame / rate >= min_pause_s and idx - run > 5:
                points.append((idx - run) * frame / rate + 0.05)
            run = 0
    return points


def time_stretch(samples, rate, tempo, frame_ms=40, tol_ms=10):
    """WSOLA: change speed without changing pitch. tempo < 1 slows down (0.9 = 90 %)."""
    if abs(tempo - 1.0) < 1e-3 or len(samples) < 4:
        return samples
    from operator import mul
    n = max(64, int(rate * frame_ms / 1000)) // 2 * 2
    hs = n // 2                                  # synthesis hop
    ha = hs * tempo                              # analysis hop
    tol = int(rate * tol_ms / 1000)
    x = [0.0] * (tol + n) + [float(v) for v in samples] + [0.0] * (2 * n + 2 * tol)
    base = tol + n                               # index of samples[0] inside x
    win = [0.5 - 0.5 * math.cos(2 * math.pi * i / n) for i in range(n)]
    out_len = int(len(samples) / tempo) + n
    out = [0.0] * (out_len + n)
    norm = [0.0] * (out_len + n)
    prev = base - hs                             # analysis position of previous frame
    k = 0
    while True:
        pos_out = k * hs
        if pos_out >= out_len:
            break
        nominal = int(base - hs + k * ha)
        target = prev + hs                       # natural continuation of previous frame
        if k == 0:
            best = nominal
        else:
            ref = x[target:target + n:4]
            best, best_c = nominal, -1e30
            for d in range(-tol, tol + 1, 4):    # coarse search on every 4th sample
                c = sum(map(mul, ref, x[nominal + d:nominal + d + n:4]))
                if c > best_c:
                    best, best_c = nominal + d, c
            ref = x[target:target + n:2]
            coarse, best_c = best, -1e30
            for d in range(-3, 4):               # refine around the coarse optimum
                c = sum(map(mul, ref, x[coarse + d:coarse + d + n:2]))
                if c > best_c:
                    best, best_c = coarse + d, c
        seg = x[best:best + n]
        for i in range(n):
            out[pos_out + i] += seg[i] * win[i]
            norm[pos_out + i] += win[i]
        prev = best
        k += 1
    start = n - hs                               # first frame starts half a frame early
    res = array("h")
    for i in range(start, start + int(len(samples) / tempo)):
        v = out[i] / norm[i] if norm[i] > 1e-3 else 0.0
        res.append(max(-32768, min(32767, int(v))))
    return res
