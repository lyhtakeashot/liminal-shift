"""F4 取证：量 assets/audio/voice/*.wav 的首尾静音与总时长。

目的：判断「句号处没停顿」是素材问题还是逻辑问题。
- 每条 wav = 一句台词；若文件末尾本来就留了可听出来的静音，
  那是素材自带留白（逻辑层可以直接靠它）；若被裁到最后一个字就收声，
  则句间停顿必须由逻辑层（hearsay.LINE_GAP）补。
- 控制台是 GBK，只输出 ASCII。
"""
import glob
import os
import wave

import numpy as np

THR = 0.02        # ≈ -34 dBFS，比 _voice_post.py 的 -45dB 更保守
WIN = 0.01        # 10ms 窗口


def tail_silence(a, sr):
    n = max(1, int(sr * WIN))
    k = len(a) // n
    last = -1
    for w in range(k):
        seg = a[w * n:(w + 1) * n]
        if np.max(np.abs(seg)) >= THR:
            last = w
    if last < 0:
        return len(a) / sr
    return (len(a) - (last + 1) * n) / sr


def head_silence(a, sr):
    n = max(1, int(sr * WIN))
    k = len(a) // n
    for w in range(k):
        seg = a[w * n:(w + 1) * n]
        if np.max(np.abs(seg)) >= THR:
            return w * n / sr
    return len(a) / sr


rows = []
for p in sorted(glob.glob("assets/audio/voice/*.wav")):
    with wave.open(p, "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = w.readframes(w.getnframes())
    a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    dur = len(a) / sr
    rows.append((os.path.basename(p), dur, head_silence(a, sr), tail_silence(a, sr)))

print("file                 dur    head_s  tail_s")
for name, dur, h, t in rows:
    print(f"{name:20s} {dur:6.2f}  {h:6.3f}  {t:6.3f}")

if rows:
    tails = [r[3] for r in rows]
    print(f"COUNT={len(rows)}")
    print(f"TAIL min={min(tails):.3f} max={max(tails):.3f} "
          f"mean={sum(tails)/len(tails):.3f}")
    # 句间实际可听留白 = 上句尾静音 + 下句首静音（逻辑层补之前）
    print("HEARABLE_GAP_WITHOUT_LOGIC = head_next + tail_prev "
          "(per pair, same scene order)_")
    by_scene = {}
    for name, dur, h, t in rows:
        scene, idx = name[:-4].rsplit("_", 1)
        by_scene.setdefault(scene, {})[int(idx)] = (h, t)
    for scene in sorted(by_scene):
        d = by_scene[scene]
        seq = []
        for i in range(3):
            if i in d and i + 1 in d:
                seq.append(f"{d[i][1] + d[i+1][0]:.3f}")
        print(f"{scene:10s} " + " ".join(seq))