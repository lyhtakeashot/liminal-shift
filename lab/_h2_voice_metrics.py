"""H2 语音体检：28 条源 WAV 的客观指标（不替代人耳，用来定位「AI 嘟嘟声」的物理来源）。

只读，不改任何文件。输出：
  lab/_h2_voice_metrics.txt  （UTF-8 明细）
  stdout                     （纯 ASCII 汇总，Windows 控制台是 GBK）

查什么：
  1) 时长 / 峰值 / RMS / DC 偏置 / 削波
  2) 首尾静音（TTS 常见的「叮」多半贴在开头或结尾 0.1~0.3s）
  3) 单音检测：整段 FFT 里比邻域中位数高 20 倍以上的窄峰（= 正弦/蜂鸣/金属泛音）
  4) 50/60Hz 工频哼声
  5) 高频占比（8kHz 以上，AI 气声/金属味的常见落点）
  6) 逐样本跳变（爆音/咔哒）
"""
import glob
import os
import wave

import numpy as np

ROOT = os.path.join("assets", "audio", "voice")
OUT = os.path.join("lab", "_h2_voice_metrics.txt")


def read_wav(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        sr = w.getframerate()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        raw = w.readframes(n)
    assert sw == 2, (path, sw)
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def tones(x, sr, top=3):
    """整段 FFT：找比邻域中位数高 20× 的窄峰（去掉 <80Hz 与直流）。"""
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    lo = np.searchsorted(freqs, 80.0)
    hi = np.searchsorted(freqs, min(sr / 2.0, 11025.0))
    s = spec[lo:hi]
    f = freqs[lo:hi]
    out = []
    for i in range(2, len(s) - 2):
        nbh = np.concatenate([s[max(0, i - 12):i - 2], s[i + 3:i + 13]])
        med = float(np.median(nbh)) + 1e-12
        if s[i] > 20.0 * med and s[i] > s[i - 1] and s[i] >= s[i + 1]:
            out.append((float(f[i]), float(s[i] / med)))
    out.sort(key=lambda t: -t[1])
    # 同一簇只留最强的一个（±30Hz 内）
    kept = []
    for fr, pr in out:
        if all(abs(fr - k[0]) > 30.0 for k in kept):
            kept.append((fr, pr))
        if len(kept) >= top:
            break
    return kept


def hum(x, sr):
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)

    def band(f0, w=1.5):
        m = (freqs >= f0 - w) & (freqs <= f0 + w)
        return float(spec[m].max()) if m.any() else 0.0

    ref = float(np.median(spec[(freqs >= 200) & (freqs <= 2000)])) + 1e-12
    return band(50.0) / ref, band(60.0) / ref


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "*.wav")))
    rows = []
    for p in files:
        x, sr = read_wav(p)
        name = os.path.basename(p)
        dur = len(x) / sr
        peak = float(np.max(np.abs(x)))
        rms = float(np.sqrt(np.mean(x * x)))
        dc = float(np.mean(x))
        clip = int(np.sum(np.abs(x) >= 0.999))
        thr = max(0.004, peak * 0.02)
        nz = np.nonzero(np.abs(x) > thr)[0]
        head = float(nz[0] / sr) if len(nz) else dur
        tail = float((len(x) - 1 - nz[-1]) / sr) if len(nz) else dur
        spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
        hf = float(spec[freqs >= 8000].sum() / (spec.sum() + 1e-12))
        d = np.abs(np.diff(x))
        jumps = int(np.sum(d > 0.25))
        t = tones(x, sr)
        h50, h60 = hum(x, sr)
        rows.append(dict(name=name, dur=dur, peak=peak, rms=rms, dc=dc, clip=clip,
                         head=head, tail=tail, hf=hf, jumps=jumps, tones=t,
                         h50=h50, h60=h60))

    lines = []
    lines.append("# H2 语音体检（只读；python numpy）\n")
    lines.append("name\tdur_s\tpeak\trms\tdc\tclip\thead_s\ttail_s\thf8k\tjumps\t50Hz\t60Hz\ttones")
    for r in rows:
        ts = "; ".join("%.0fHz×%.0f" % (f, pr) for f, pr in r["tones"])
        lines.append("%s\t%.3f\t%.3f\t%.3f\t%+.4f\t%d\t%.3f\t%.3f\t%.4f\t%d\t%.1f\t%.1f\t%s" % (
            r["name"], r["dur"], r["peak"], r["rms"], r["dc"], r["clip"],
            r["head"], r["tail"], r["hf"], r["jumps"], r["h50"], r["h60"], ts))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # ---- ASCII 汇总 ----
    print("files=%d total_s=%.1f" % (len(rows), sum(r["dur"] for r in rows)))
    print("dur min=%.2f max=%.2f mean=%.2f" % (min(r["dur"] for r in rows),
                                               max(r["dur"] for r in rows),
                                               sum(r["dur"] for r in rows) / len(rows)))
    print("peak min=%.3f max=%.3f  rms mean=%.3f" % (min(r["peak"] for r in rows),
                                                     max(r["peak"] for r in rows),
                                                     sum(r["rms"] for r in rows) / len(rows)))
    print("clipped_files=%d worst_jumps=%d" % (sum(1 for r in rows if r["clip"] > 0),
                                               max(r["jumps"] for r in rows)))
    print("head_silence max=%.3f (files>0.20s: %d)" % (
        max(r["head"] for r in rows), sum(1 for r in rows if r["head"] > 0.20)))
    print("tail_silence max=%.3f (files>0.20s: %d)" % (
        max(r["tail"] for r in rows), sum(1 for r in rows if r["tail"] > 0.20)))
    strong = [r for r in rows if r["tones"] and r["tones"][0][1] > 40.0]
    print("files_with_strong_tone(>40x neighbourhood)=%d" % len(strong))
    for r in strong[:8]:
        print("  %s  %s" % (r["name"], "; ".join("%.0fHz x%.0f" % t for t in r["tones"])))
    print("hum50_max=%.1f hum60_max=%.1f" % (max(r["h50"] for r in rows), max(r["h60"] for r in rows)))
    print("hf8k mean=%.4f max=%.4f" % (sum(r["hf"] for r in rows) / len(rows),
                                       max(r["hf"] for r in rows)))
    print("WROTE " + OUT)


main()