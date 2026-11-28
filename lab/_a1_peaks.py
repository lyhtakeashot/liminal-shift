"""A1 语音峰值实测（改前）：直接读 assets/audio/voice/*.wav 的 PCM，不经 Godot import。"""
import glob
import math
import os
import struct
import wave

SCENES = ["a1_bang", "a2_well", "a2_field", "a3_field", "a4_site", "a4_field", "a5_road"]
rows = []
for sc in SCENES:
    for ln in range(4):
        p = os.path.join("assets/audio/voice", "%s_%d.wav" % (sc, ln))
        w = wave.open(p)
        ch, sw, sr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(nf)
        w.close()
        assert sw == 2, (p, sw)
        n = len(raw) // 2
        vals = struct.unpack("<%dh" % n, raw[: n * 2])
        peak = max(abs(v) for v in vals) / 32768.0
        rms = math.sqrt(sum(float(v) * v for v in vals) / max(n, 1)) / 32768.0
        rows.append((sc, ln, ch, sr, nf / float(sr), peak, rms))

peaks = [r[5] for r in rows]
lo, hi = min(peaks), max(peaks)
spread = 20.0 * math.log10(hi / lo)
print("count=%d peak_min=%.4f peak_max=%.4f spread_db=%.2f" % (len(rows), lo, hi, spread))
print("target=0.85  gain_min=%.3f gain_max=%.3f" % (0.85 / hi, 0.85 / lo))
print("%-9s %3s %2s %6s %7s %7s %7s %7s" % ("scene", "ln", "ch", "rate", "sec", "peak", "rms", "gain"))
for sc, ln, ch, sr, sec, pk, rms in rows:
    print("%-9s %3d %2d %6d %7.2f %7.4f %7.4f %7.3f" % (sc, ln, ch, sr, sec, pk, rms, 0.85 / pk))