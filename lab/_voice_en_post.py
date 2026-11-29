"""把 qwen-media（bailian_tts）出的 24 条英文 TTS 原始 wav 处理成游戏可用的配音。

用法：
    python lab/_voice_en_post.py              # 只处理到 lab/_tts_en_post/，不动 assets
    python lab/_voice_en_post.py --write      # 处理并落到 assets/audio/voice/en/

跟 `lab/_voice_post.py`（中文 28 条）同一套口径，差别只有两点：
  · **不做音高变换**——甲乙分两个 TTS 音色（见 `lab/_voice_gen.py` 的 `VOICE_MAP`），
    本来就不是一副嗓子，再用 asetrate 改就是把人声改坏。
  · 目标目录是 `assets/audio/voice/en/`，不覆盖中文。
  · `--write` 时额外落一份 `assets/audio/voice/en/voice_map.json`（每行实际用的音色 ID），
    门禁 L6a 拿它对账：Godot 侧没法从音频反推音色，所以「用了哪个音色」必须由流水线留下来。

⚠️ **送进 TTS 的文本必须先剥掉 `A:` / `B:` 前缀**（本仓库的原始 wav 就是这么生成的）。
bailian_tts 会把前缀当正文念出来：实测 `"B: Fair enough."` 长 1.60s 且在 0.44s 处有一个
274ms 的内部停顿（= 先念了字母「B」再念句子），去掉前缀的 `"Fair enough."` 只有 1.04s、
无内部停顿。字幕已经标了说话人，配音里再念一遍 A/B 是多余的。
生成命令（PowerShell，`$t = $l.en -replace '^[AB]:\s*', ''`）：
    node qwen-media.mjs tts $t --voice $l.voice --out lab/_tts_en/<scene>_<i>.wav

四件事：
1. 统一 22050Hz / 单声道 / 16bit PCM（跟原工程一致，.import 走 compress/mode=0 无损）；
2. 掐首尾静音（-45dB / 20ms），按下 E 之后不能干等；
3. 起音 10ms 淡入（防爆音）；
4. 峰值统一到 0.85（audio.gd 的 VOICE_TARGET_PEAK），保证不削波。
"""

import array
import json
import os
import subprocess
import sys
import wave

SR = 22050
TARGET_PEAK = 0.85
FFMPEG = (r"C:\Users\lyh\AppData\Local\Microsoft\WinGet\Packages"
          r"\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
          r"\ffmpeg-8.1.2-full_build\bin\ffmpeg.exe")

LINES = "lab/_voice_en_lines.json"
RAW_DIR = "lab/_tts_en"
TMP_DIR = "lab/_tts_en_post"
DST_DIR = "assets/audio/voice/en"
VOICE_MAP_JSON = "voice_map.json"


def _load_voice_map():
    """从 `lab/_voice_gen.py` 取「场景 → (A 音色, B 音色)」，保证流水线与生成端同一张表。"""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _voice_gen import VOICE_MAP
    return VOICE_MAP


def voice_for(vmap, scene, i):
    pair = vmap.get(scene)
    return pair[int(i) % 2] if pair else ""

AF = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,"
      "areverse,"
      "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,"
      "areverse,"
      "afade=t=in:st=0:d=0.01,"
      # 尾巴也淡出 5ms：-45dB 的掐静音门槛会留下一点残响，实测有两条尾样本
      # 到了 0.0201/0.0208（门禁 L3 卡 |x|≤0.02）。5ms 听不出来，但把尾巴压到 ~0。
      "areverse,afade=t=in:st=0:d=0.005,areverse")


def convert(src, dst):
    """ffmpeg：重采样 + 掐首尾静音 + 起音淡入。"""
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", src,
           "-ac", "1", "-ar", str(SR), "-af", AF,
           "-c:a", "pcm_s16le", dst]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[:400])


def normalize(path):
    """整条按峰值缩放到 TARGET_PEAK。返回 dict（peak_in / peak_out / dur / rms / first / last）。"""
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        raw = w.readframes(n)
        assert w.getnchannels() == 1 and w.getsampwidth() == 2 and w.getframerate() == SR
    a = array.array("h")
    a.frombytes(raw)
    peak = max((abs(v) for v in a), default=0)
    dur = n / float(SR)
    if peak == 0:
        return {"peak_in": 0.0, "peak_out": 0.0, "dur": dur, "rms": 0.0,
                "first": 0.0, "last": 0.0}
    gain = (TARGET_PEAK * 32767.0) / peak
    for i, v in enumerate(a):
        s = int(round(v * gain))
        a[i] = 32767 if s > 32767 else (-32768 if s < -32768 else s)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(a.tobytes())
    return {
        "peak_in": peak / 32768.0,
        "peak_out": max((abs(v) for v in a), default=0) / 32768.0,
        "dur": len(a) / float(SR),
        "rms": (sum(float(v) * v for v in a) / max(1, len(a))) ** 0.5 / 32768.0,
        "first": a[0] / 32768.0,
        "last": a[-1] / 32768.0,
    }


def main():
    write = "--write" in sys.argv
    with open(LINES, "r", encoding="utf-8") as f:
        lines = json.load(f)
    os.makedirs(TMP_DIR, exist_ok=True)
    if write:
        os.makedirs(DST_DIR, exist_ok=True)
    rows, miss = [], []
    vmap = _load_voice_map()
    used = {}
    for it in lines:
        key = "%s_%d" % (it["scene"], it["i"])
        src = os.path.join(RAW_DIR, key + ".wav")
        if not os.path.exists(src):
            miss.append(key)
            continue
        dst = os.path.join(TMP_DIR, key + ".wav")
        convert(src, dst)
        m = normalize(dst)
        voice = voice_for(vmap, it["scene"], it["i"])
        used[key] = voice
        rows.append((key, voice, m))
        if write:
            import shutil
            shutil.copy2(dst, os.path.join(DST_DIR, key + ".wav"))
    if write:
        with open(os.path.join(DST_DIR, VOICE_MAP_JSON), "w", encoding="utf-8", newline="\n") as f:
            json.dump(used, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
    for key, voice, m in rows:
        print("%-12s %-6s peak_in=%.4f peak_out=%.4f dur=%.2fs rms=%.3f first=%+.5f last=%+.5f"
              % (key, voice, m["peak_in"], m["peak_out"], m["dur"], m["rms"],
                 m["first"], m["last"]))
    durs = [m["dur"] for _, _, m in rows]
    print("COUNT=%d MISSING=%s" % (len(rows), miss))
    if durs:
        print("DUR min=%.2f max=%.2f total=%.1fs" % (min(durs), max(durs), sum(durs)))
    if rows:
        # 直接贴给 scripts/audio.gd 的 VOICE_PEAKS_EN（实测峰值，单位满刻度 1.0）
        print("---- VOICE_PEAKS_EN ----")
        out = []
        for key, _, m in rows:
            out.append('"%s": %.6f,' % (key, m["peak_out"]))
        for i in range(0, len(out), 2):
            print("\t" + " ".join(out[i:i + 2]))
    print("WROTE" if write else "DRY-RUN（加 --write 才覆盖 assets/audio/voice/en）")


if __name__ == "__main__":
    main()