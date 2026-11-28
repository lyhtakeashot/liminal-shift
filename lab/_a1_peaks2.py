"""A1 voice peak audit (BRIDGE): measure PCM peaks of assets/audio/voice/*.wav,
emit a GDScript-ready const table + before/after peak table for the feedback doc.
ASCII-only prints (console is GBK)."""
import glob
import math
import os
import struct
import wave

SCENES = ["a1_bang", "a2_well", "a2_field", "a3_field", "a4_site", "a4_field", "a5_road"]
TARGET = 0.85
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

out = []
def w_(s=""):
    out.append(s)

# 1) GDScript const table (6 decimals)
w_("=== GDScript const (VOICE_PEAKS) ===")
w_("const VOICE_PEAKS := {")
for sc, ln, ch, sr, sec, pk, rms in rows:
    w_('\t"%s_%d": %.6f,' % (sc, ln, pk))
w_("}")
w_("")

peaks = [r[5] for r in rows]
lo, hi = min(peaks), max(peaks)
spread = 20.0 * math.log10(hi / lo)
after = [TARGET for _ in rows]
w_("=== before ===")
w_("count=%d peak_min=%.6f peak_max=%.6f spread_db=%.2f" % (len(rows), lo, hi, spread))
w_("gain_min=%.4f gain_max=%.4f" % (TARGET / hi, TARGET / lo))
w_("")
w_("=== after (peak * gain, target=%.2f) ===" % TARGET)
w_("after_min=%.6f after_max=%.6f after_spread_db=%.4f"
   % (min(after), max(after), 20.0 * math.log10(max(after) / min(after))))
w_("")
w_("=== per-file table (markdown) ===")
w_("| %-12s | %8s | %8s | %8s | %8s | %7s |" %
   ("key", "peak_before", "gain", "peak_after", "rms", "sec"))
w_("|---|---|---|---|---|---|")
for sc, ln, ch, sr, sec, pk, rms in rows:
    w_("| %s_%d | %.4f | %.4f | %.4f | %.4f | %.2f |"
       % (sc, ln, pk, TARGET / pk, pk * (TARGET / pk), rms, sec))
w_("")
w_("=== db of each file relative to the loudest (before) ===")
for sc, ln, ch, sr, sec, pk, rms in rows:
    w_("%s_%d %.2f dB" % (sc, ln, 20.0 * math.log10(pk / hi)))

txt = "\n".join(out) + "\n"
os.makedirs("lab", exist_ok=True)
with open("lab/_a1_peaks2_out.txt", "w", encoding="utf-8") as f:
    f.write(txt)
print(txt)