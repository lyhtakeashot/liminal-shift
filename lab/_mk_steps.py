# -*- coding: utf-8 -*-
"""生成 F5 的三个「按地面材质分档」脚步音（从零合成，不引外部素材）。

用法（Windows GBK 控制台，别直接 print 中文，只 print ASCII）：
    python lab/_mk_steps.py            # 只算指标，不落盘
    python lab/_mk_steps.py --write    # 落盘 assets/audio/steps/*.wav

规格（任务书 F5 §1）：
    · 22050Hz / 单声道 / 16bit PCM
    · 时长 60~120ms
    · 峰值 0.6（先归一化再应用首尾 3ms 线性淡入淡出，故实测峰值仍在 0.6 附近）
    · 首尾各 3ms 淡入淡出（防爆音）

三档音色（靠频谱质心拉开差距，不是靠音量）：
    step_grass  低通柔和噪声（闷）
    step_path   高频短促点击（亮、脆）
    step_field  中频噪声 + 低频闷响（土/泥）

确定性：所有随机数用固定 seed，重跑逐样本一致（不依赖 numpy 版本之外的任何东西）。
"""
import math
import os
import sys
import wave

import numpy as np

SR = 22050
PEAK_TARGET = 0.6
FADE_MS = 3.0
OUT_DIR = os.path.join("assets", "audio", "steps")

SPECS = {
    # key          时长ms  seed
    "step_grass": (90, 1926),
    "step_path": (60, 1951),
    "step_field": (110, 2026),
}


def n_samples(ms):
    """时长 -> 采样数（四舍五入；与老门禁 audio_check 的 EXPECT_FRAMES 同算法）。"""
    return int(round(ms / 1000.0 * SR))


def one_pole_lp(x, cutoff):
    """一阶低通（RC 离散化）。cutoff=Hz。"""
    a = 1.0 - math.exp(-2.0 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(x.size):
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


def one_pole_hp(x, cutoff):
    """一阶高通 = 原信号 - 低通。"""
    return x - one_pole_lp(x, cutoff)


def env_ar(n, attack_ms, tau_ms):
    """attack(线性) + 指数衰减包络。"""
    t = np.arange(n) / float(SR)
    a = max(1, int(round(attack_ms / 1000.0 * SR)))
    env = np.ones(n)
    env[:a] = np.linspace(0.0, 1.0, a, endpoint=False)
    decay = np.exp(-np.maximum(0.0, t - attack_ms / 1000.0) / (tau_ms / 1000.0))
    return env * decay


def damped_sine(n, freq, tau_ms, phase=0.0):
    t = np.arange(n) / float(SR)
    return np.sin(2.0 * math.pi * freq * t + phase) * np.exp(-t / (tau_ms / 1000.0))


def synth(key):
    ms, seed = SPECS[key]
    n = n_samples(ms)
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n)

    if key == "step_grass":
        # 草地：两层低通把 1kHz 以上基本削掉，只剩「沙」的闷响。
        body = one_pole_lp(one_pole_lp(noise, 900.0), 550.0)
        x = body * env_ar(n, attack_ms=4.0, tau_ms=30.0)
    elif key == "step_path":
        # 土路 / 石板：高通噪声（脆）+ 3.2kHz 阻尼正弦（短促点击）。
        body = one_pole_hp(noise, 1400.0)
        click = damped_sine(n, 3200.0, tau_ms=5.0) * 0.9
        hiss = one_pole_hp(one_pole_hp(noise, 3000.0), 2500.0) * 0.5
        x = (body + click + hiss) * env_ar(n, attack_ms=1.5, tau_ms=13.0)
    elif key == "step_field":
        # 田埂 / 泥：中频噪声 + 85Hz 闷响（陷进土里那一下）。
        body = one_pole_hp(one_pole_lp(noise, 1600.0), 180.0)
        thump = damped_sine(n, 85.0, tau_ms=38.0) * 1.1
        x = (body * 0.9 + thump) * env_ar(n, attack_ms=3.0, tau_ms=45.0)
    else:
        raise SystemExit("unknown key %s" % key)

    x = x - float(np.mean(x))                     # 去直流（16bit 落盘后不会有偏移）
    peak = float(np.max(np.abs(x)))
    if peak <= 0:
        raise SystemExit("%s: 空信号" % key)
    x = x * (PEAK_TARGET / peak)                  # 先归一化到目标峰值
    f = max(1, int(round(FADE_MS / 1000.0 * SR)))
    ramp = np.linspace(0.0, 1.0, f)
    x[:f] *= ramp
    x[-f:] *= ramp[::-1]
    return x


def to_pcm16(x):
    return np.clip(np.round(x * 32767.0), -32768, 32767).astype("<i2")


def metrics(x):
    n = x.size
    dur = n / float(SR)
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x ** 2)))
    # 频谱质心（能量加权）
    win = np.hanning(n)
    spec = np.abs(np.fft.rfft(x * win))
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    centroid = float(np.sum(freqs * spec) / max(np.sum(spec), 1e-12))
    # 三个频带的能量占比
    e = spec ** 2
    tot = max(float(np.sum(e)), 1e-12)
    low = float(np.sum(e[freqs < 500.0]) / tot)
    mid = float(np.sum(e[(freqs >= 500.0) & (freqs < 2000.0)]) / tot)
    high = float(np.sum(e[freqs >= 2000.0]) / tot)
    # 过零率（越高越「沙/脆」）
    zcr = float(np.mean(np.abs(np.diff(np.signbit(x).astype(np.int8)))))
    return {
        "n": n, "dur": dur, "peak": peak, "rms": rms, "centroid": centroid,
        "low": low, "mid": mid, "high": high, "zcr": zcr,
        "head": float(abs(x[0])), "tail": float(abs(x[-1])),
        "h1ms": float(np.max(np.abs(x[:max(1, int(round(0.001 * SR)))]))),
        "t1ms": float(np.max(np.abs(x[-max(1, int(round(0.001 * SR))):]))),
    }


def main():
    write = "--write" in sys.argv
    if write:
        os.makedirs(OUT_DIR, exist_ok=True)
    rows = {}
    for key in SPECS:
        x = synth(key)
        m = metrics(x)
        rows[key] = m
        if write:
            pcm = to_pcm16(x)
            path = os.path.join(OUT_DIR, key + ".wav")
            with wave.open(path, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(SR)
                w.writeframes(pcm.tobytes())
            print("WROTE %s frames=%d bytes=%d" % (path, pcm.size, pcm.nbytes))

    print("KEY          dur_ms  frames  peak   rms     centroid  low%%  mid%%  high%%  zcr")
    for key in SPECS:
        m = rows[key]
        print("%-12s %6.1f  %6d  %.3f  %.4f  %7.1f   %4.1f  %4.1f  %4.1f   %.3f"
              % (key, m["dur"] * 1000.0, m["n"], m["peak"], m["rms"], m["centroid"],
                 m["low"] * 100.0, m["mid"] * 100.0, m["high"] * 100.0, m["zcr"]))

    # 自检（写进反馈的数字就是这几条）
    fails = []
    for key in SPECS:
        m = rows[key]
        if not (0.060 <= m["dur"] <= 0.120):
            fails.append("%s duration %.3fs out of 60-120ms" % (key, m["dur"]))
        if abs(m["peak"] - PEAK_TARGET) > 0.01:
            fails.append("%s peak %.3f != %.2f" % (key, m["peak"], PEAK_TARGET))
        if m["head"] > 1e-6 or m["tail"] > 1e-6:
            fails.append("%s 首/尾采样非零（%.2e / %.2e），淡入淡出没生效"
                         % (key, m["head"], m["tail"]))
        if m["h1ms"] > 0.5 * m["peak"] or m["t1ms"] > 0.5 * m["peak"]:
            fails.append("%s 首/尾 1ms 就有 %.3f/%.3f（>半峰值），淡入淡出太短"
                         % (key, m["h1ms"], m["t1ms"]))

    c = {k: rows[k]["centroid"] for k in SPECS}
    if not (c["step_grass"] < c["step_field"] < c["step_path"]):
        fails.append("质心排序不是 grass(%.0f) < field(%.0f) < path(%.0f)"
                     % (c["step_grass"], c["step_field"], c["step_path"]))
    if not (c["step_path"] - c["step_grass"] > 900.0):
        fails.append("path 与 grass 质心差只有 %.0fHz（不够分得开）"
                     % (c["step_path"] - c["step_grass"]))

    print("CENTROID_GAP grass=%.0f field=%.0f path=%.0f" % (c["step_grass"], c["step_field"], c["step_path"]))
    if fails:
        print("STEPS_FAIL")
        for f in fails:
            print("  -", f)
        return 1
    print("STEPS_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())