#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""倒谱（cepstrum）版 F0 估算 —— 诊断用：自相关/YIN 在同一副嗓子上都飘 ±25%，
怀疑是倍频误判；倒谱对谐波族的分辨更稳，用来判断「真实 F0 到底是多少」。

用法：python lab/_voice_f0_ceps.py lab/_tts_en_post
"""
import array
import glob
import os
import statistics
import sys
import wave

import numpy as np


def ceps_median(path):
    w = wave.open(path, "rb")
    sr = w.getframerate()
    a = array.array("h")
    a.frombytes(w.readframes(w.getnframes()))
    x = np.asarray(a, dtype=np.float64) / 32768.0
    n = len(x)
    F, H = 1024, 512
    starts = list(range(0, max(0, n - F + 1), H))
    if not starts:
        return 0.0, 0
    rms = np.array([np.sqrt(np.mean(x[s:s + F] ** 2)) for s in starts])
    top = rms.max()
    if top <= 0:
        return 0.0, 0
    keep = [s for s, r in zip(starts, rms) if r >= 0.3 * top][:40]
    out = []
    for s in keep:
        fr = x[s:s + F] * np.hanning(F)
        mag = np.abs(np.fft.rfft(fr)) + 1e-9
        cep = np.fft.irfft(np.log(mag))
        lo, hi = int(sr / 400), int(sr / 60)
        seg = cep[lo:hi + 1]
        if seg.size == 0:
            continue
        k = int(np.argmax(seg))
        if seg[k] <= 0:
            continue
        out.append(sr / (lo + k))
    return (statistics.median(out) if out else 0.0), len(out)


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "assets/audio/voice/en"
    for p in sorted(glob.glob(os.path.join(d, "*.wav"))):
        m, c = ceps_median(p)
        print("%-12s F0=%6.1f frames=%d" % (os.path.basename(p)[:-4], m, c))


if __name__ == "__main__":
    main()