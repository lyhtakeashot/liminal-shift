#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""打印一组文件在某个帧上的低频谐波峰，用来核对 F0 估得对不对（人工看间距）。

用法：python lab/_voice_peaks_fft.py lab/_tts_probe/*.wav
（Windows 的 PowerShell 不展开通配符给 python，所以接受目录或逐个路径）
"""
import array
import glob
import os
import sys
import wave

import numpy as np


def show(path, lo=100.0, hi=1200.0, topn=12):
    w = wave.open(path, "rb")
    sr = w.getframerate()
    a = array.array("h")
    a.frombytes(w.readframes(w.getnframes()))
    x = np.asarray(a, dtype=np.float64) / 32768.0
    F = 2048
    nseg = max(1, len(x) // F)
    # 取能量最强的 2048 点窗口
    best_s, best_e = 0, -1.0
    for s in range(0, max(1, len(x) - F + 1), F // 2):
        e = float(np.sum(x[s:s + F] ** 2))
        if e > best_e:
            best_e, best_s = e, s
    fr = x[best_s:best_s + F] * np.hanning(F)
    mag = np.abs(np.fft.rfft(fr, 8192))
    freqs = np.fft.rfftfreq(8192, 1.0 / sr)
    band = (freqs >= lo) & (freqs <= hi)
    m, f = mag[band], freqs[band]
    # 找局部峰
    pk = []
    for k in range(1, len(m) - 1):
        if m[k] > m[k - 1] and m[k] > m[k + 1]:
            pk.append((m[k], f[k]))
    pk.sort(reverse=True)
    top = sorted([fc for _, fc in pk[:topn]])
    print("%-14s top peaks Hz: %s" % (os.path.basename(path)[:-4],
                                      " ".join("%.0f" % v for v in top)))
    if len(top) >= 2:
        diffs = [round(top[i + 1] - top[i]) for i in range(len(top) - 1)]
        print("%-14s spacing(差分): %s（最小的那个≈F0）" % ("", diffs))


def main():
    args = sys.argv[1:] or ["lab/_tts_probe"]
    paths = []
    for a in args:
        if os.path.isdir(a):
            paths += sorted(glob.glob(os.path.join(a, "*.wav")))
        else:
            paths.append(a)
    for p in paths:
        show(p)


if __name__ == "__main__":
    main()