#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自相关「第一个强峰」版 F0 —— 用来压住倍频误判，并给门禁 `_f0_median()` 定最终算法。

思路：逐帧算归一化自相关 r(lag)，先取全局最大 r*，再在 lag 从「最短周期」往大扫，
**第一个 r ≥ 0.9·r*** 的 lag 就是基音周期（而不是直接取最大那一点）。
这一招是压八度错误的经典做法：真周期的峰往往是第二高的，取最大常取到 2 倍频。

参数：降采样 2 倍（11025Hz）/ 帧长 512 / 帧移 256 / lag 27..183（400..60Hz）/
最多 30 帧 / 帧 RMS ≥ 0.3·最响帧 / 峰高 < 0.35 当清音；抛物线插值细化。
纯 numpy 只为快，算法本身在 GDScript 里一行行照抄。

用法：python lab/_voice_f0_acf.py lab/_tts_en_post
"""
import array
import glob
import hashlib
import os
import statistics
import sys
import wave

import numpy as np

SCENES = ["a1_bang", "a2_well", "a2_field", "a3_field", "a4_site", "a5_road"]
LINES = 4
DEC = 2
FRAME = 512
HOP = 256
MAX_FRAMES = 30
ENERGY_KEEP = 0.3
PEAK_MIN = 0.35
FIRST_PEAK_RATIO = 0.9


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 16), b""):
            h.update(c)
    return h.hexdigest()


def f0_median(path):
    w = wave.open(path, "rb")
    sr = w.getframerate()
    a = array.array("h")
    a.frombytes(w.readframes(w.getnframes()))
    x = np.asarray(a, dtype=np.float64) / 32768.0
    x = x[::DEC]
    sr2 = sr / DEC
    n = len(x)
    starts = list(range(0, max(0, n - FRAME + 1), HOP))
    if not starts:
        return 0.0, 0
    rms = np.array([np.sqrt(np.mean(x[s:s + FRAME] ** 2)) for s in starts])
    top = rms.max()
    if top <= 0:
        return 0.0, 0
    keep = [s for s, r in zip(starts, rms) if r >= ENERGY_KEEP * top]
    if len(keep) > MAX_FRAMES:
        keep = [keep[int(k * len(keep) / MAX_FRAMES)] for k in range(MAX_FRAMES)]
    lo, hi = int(sr2 / 400), int(sr2 / 60)
    out = []
    for s in keep:
        fr = x[s:s + FRAME]
        e = float(np.dot(fr, fr))
        if e <= 1e-9:
            continue
        r = np.array([float(np.dot(fr[:FRAME - lag], fr[lag:])) for lag in range(0, hi + 2)]) / e
        band = r[lo:hi + 1]
        if band.size == 0:
            continue
        best = band.max()
        if best < PEAK_MIN:
            continue
        lags = np.where(band >= FIRST_PEAK_RATIO * best)[0]
        lag = int(lags[0]) + lo
        # 抛物线插值（在 lag-1,lag,lag+1 上）
        if lo < lag < hi:
            y0, y1, y2 = r[lag - 1], r[lag], r[lag + 1]
            den = y0 - 2 * y1 + y2
            if abs(den) > 1e-12:
                lag = lag + 0.5 * (y0 - y2) / den
        out.append(sr2 / lag)
    return (statistics.median(out) if out else 0.0), len(out)


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "assets/audio/voice/en"
    rows = {}
    for p in sorted(glob.glob(os.path.join(d, "*.wav"))):
        k = os.path.basename(p)[:-4]
        f0, nf = f0_median(p)
        rows[k] = (f0, md5(p))
        print("%-12s F0=%6.1f Hz frames=%2d md5=%s" % (k, f0, nf, rows[k][1][:8]))
    print("\n---- 同 zone A/B ----")
    bad = 0
    for scene in SCENES:
        for ai in range(0, LINES, 2):
            ka, kb = "%s_%d" % (scene, ai), "%s_%d" % (scene, ai + 1)
            if ka not in rows or kb not in rows:
                continue
            fa, fb = rows[ka][0], rows[kb][0]
            rel = abs(fa - fb) / max(min(fa, fb), 1.0)
            same = rows[ka][1] == rows[kb][1]
            ok = (not same) and rel >= 0.08
            bad += 0 if ok else 1
            print("%s %s(%.1f) vs %s(%.1f) rel=%.1f%% %s"
                  % (scene, ka, fa, kb, fb, rel * 100.0, "PASS" if ok else "FAIL"))
    print("\nPAIR_FAILS=%d" % bad)


if __name__ == "__main__":
    main()