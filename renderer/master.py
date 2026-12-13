"""Mastering: loudness (ITU-R BS.1770 integrated LUFS), peak limiter, intro/outro.

Stdlib only. The K-weighting filter coefficients are computed for any sample rate
(high shelf +4 dB at 1.5 kHz, high pass at 38 Hz). Peaks are sample peaks, not
true peaks; the ceiling leaves a little headroom for that.
"""
import math
from array import array
from collections import deque


def _biquad(x, b, a):
    b0, b1, b2 = (v / a[0] for v in b)
    a1, a2 = a[1] / a[0], a[2] / a[0]
    y = [0.0] * len(x)
    x1 = x2 = y1 = y2 = 0.0
    for i, v in enumerate(x):
        out = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, v, y1, out
        y[i] = out
    return y


def _k_weight(x, rate):
    w0 = 2 * math.pi * 1500.0 / rate
    A, q = 10 ** (4.0 / 40), 1 / math.sqrt(2)
    alpha, c, sa = math.sin(w0) / (2 * q), math.cos(w0), math.sqrt(A)
    shelf_b = (A * ((A + 1) + (A - 1) * c + 2 * sa * alpha), -2 * A * ((A - 1) + (A + 1) * c),
               A * ((A + 1) + (A - 1) * c - 2 * sa * alpha))
    shelf_a = ((A + 1) - (A - 1) * c + 2 * sa * alpha, 2 * ((A - 1) - (A + 1) * c),
               (A + 1) - (A - 1) * c - 2 * sa * alpha)
    w0 = 2 * math.pi * 38.0 / rate
    alpha, c = math.sin(w0) / (2 * 0.5), math.cos(w0)
    hp_b = ((1 + c) / 2, -(1 + c), (1 + c) / 2)
    hp_a = (1 + alpha, -2 * c, 1 - alpha)
    return _biquad(_biquad(x, shelf_b, shelf_a), hp_b, hp_a)


def loudness(channels, rate):
    """Integrated loudness in LUFS of a list of channels (float lists, full scale = 1.0)."""
    block, step = int(0.4 * rate), int(0.1 * rate)
    n = min(len(c) for c in channels)
    if n < block:
        return -70.0
    sums = []
    for ch in channels:
        k = _k_weight(ch, rate)
        cum = [0.0]
        for v in k:
            cum.append(cum[-1] + v * v)
        sums.append(cum)
    z = [sum((cum[i + block] - cum[i]) / block for cum in sums)
         for i in range(0, n - block + 1, step)]
    lk = [(-0.691 + 10 * math.log10(v)) if v > 0 else -200.0 for v in z]
    gated = [v for v, l in zip(z, lk) if l > -70.0]
    if not gated:
        return -70.0
    rel = -0.691 + 10 * math.log10(sum(gated) / len(gated)) - 10.0
    final = [v for v, l in zip(z, lk) if l > -70.0 and l > rel]
    return -0.691 + 10 * math.log10(sum(final) / len(final))


def _limit(left, right, rate, ceiling, lookahead_s=0.005, release_s=0.08):
    """Gain reduction so that no sample exceeds `ceiling` (linear)."""
    n = len(left)
    need = [min(1.0, ceiling / max(abs(l), abs(r), 1e-9)) for l, r in zip(left, right)]
    look = max(1, int(lookahead_s * rate))
    win, dq = [1.0] * n, deque()
    for i in range(n + look):            # sliding minimum over [i - look, i + look]
        if i < n:
            while dq and need[dq[-1]] >= need[i]:
                dq.pop()
            dq.append(i)
        j = i - look
        while dq and dq[0] < j - look:
            dq.popleft()
        if 0 <= j < n:
            win[j] = need[dq[0]]
    coef = math.exp(-1.0 / (release_s * rate))
    g = 1.0
    for i in range(n):
        g = win[i] if win[i] < g else win[i] + (g - win[i]) * coef
        left[i] *= g
        right[i] *= g


def master(stereo, rate, target_lufs=-16.0, ceiling_db=-1.5, passes=3):
    """Interleaved int16 stereo -> (mastered int16 stereo, stats).

    Gain to the target, limit peaks, measure again; repeat (the limiter costs a little
    loudness) until within 0.2 LU or `passes` is reached. Gains always apply to the
    original signal, so limiting is done once per pass on fresh material.
    """
    src_l = [v / 32768 for v in stereo[0::2]]
    src_r = [v / 32768 for v in stereo[1::2]]
    before = loudness([src_l, src_r], rate)
    ceiling = 10 ** (ceiling_db / 20)
    gain_db = target_lufs - before
    for _ in range(passes):
        g = 10 ** (gain_db / 20)
        left, right = [v * g for v in src_l], [v * g for v in src_r]
        peak_before_limit = max(max(map(abs, left)), max(map(abs, right)))
        limited = sum(1 for l, r in zip(left, right) if max(abs(l), abs(r)) > ceiling)
        _limit(left, right, rate, ceiling)
        after = loudness([left, right], rate)
        if abs(after - target_lufs) <= 0.2:
            break
        gain_db += target_lufs - after
    out = array("h", bytes(4 * len(left)))
    out[0::2] = array("h", (max(-32768, min(32767, int(v * 32767))) for v in left))
    out[1::2] = array("h", (max(-32768, min(32767, int(v * 32767))) for v in right))
    peak = max(max(map(abs, left)), max(map(abs, right)))
    return out, {"lufs_before": round(before, 1), "gain_db": round(gain_db, 1),
                 "peak_before_limit_db": round(20 * math.log10(peak_before_limit + 1e-9), 1),
                 "samples_over_ceiling_pct": round(100 * limited / len(left), 3),
                 "lufs_after": round(after, 1), "peak_db": round(20 * math.log10(peak + 1e-9), 1)}


def placeholder_jingle(rate, seconds=3.0, freqs=(220.0, 277.18, 329.63), level_db=-24.0):
    """Soft A-major pad with fades: stand-in for a real intro/outro (stereo int16)."""
    n = int(seconds * rate)
    amp = 32768 * 10 ** (level_db / 20) / len(freqs)
    fade = int(0.6 * rate)
    out = array("h", bytes(4 * n))
    for i in range(n):
        env = min(1.0, i / fade, (n - 1 - i) / fade)
        v = int(env * amp * sum(math.sin(2 * math.pi * f * i / rate) for f in freqs))
        out[2 * i] = out[2 * i + 1] = v
    return out


def join(parts, rate, gap_s=0.5):
    """Concatenate stereo int16 parts with short silences."""
    silence = array("h", bytes(4 * int(gap_s * rate)))
    out = array("h")
    for k, p in enumerate(parts):
        if k:
            out.extend(silence)
        out.extend(p)
    return out
