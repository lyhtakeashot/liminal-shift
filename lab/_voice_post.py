"""把 qwen-media 出的 28 条 TTS 原始 wav 处理成游戏可用的配音。

用法：
    python lab/_voice_post.py            # 只处理到 lab/_tts_post/，不动 assets
    python lab/_voice_post.py --write    # 处理并覆盖 assets/audio/voice/（先备份到 lab/_voice_backup/）

做四件事：
1. 统一成 22050Hz / 单声道 / 16bit PCM（跟原工程一致，import 走 compress/mode=0 无损）；
2. **按说话人做音高变换**——MCP 的 bailian_tts 只支持一个默认音色，
   甲乙两人若同音色就成了自问自答，所以用 asetrate+atempo 造出不同嗓子；
3. 掐掉首尾静音（原火山版有 0.5~0.93s 的头静音，按下 E 后要干等）；
4. 峰值统一到 0.85（audio.gd 的 VOICE_TARGET_PEAK），并保证不削波。
"""

import os
import subprocess
import sys
import wave

SR = 22050
TARGET_PEAK = 0.85
FFMPEG = (r"C:\Users\lyh\AppData\Local\Microsoft\WinGet\Packages"
          r"\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
          r"\ffmpeg-8.1.2-full_build\bin\ffmpeg.exe")

# 说话人 → 音高系数（1.0 原声；<1 更低更老；>1 更亮更年轻）
PITCH = {}

SCENES = ["a1_bang", "a2_well", "a2_field", "a3_field",
          "a4_site", "a4_field", "a5_road"]


def convert(src, dst, k):
    """ffmpeg：重采样 + 音高变换 + 掐首尾静音 + 起音淡入。"""
    if abs(k - 1.0) < 0.01:
        af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,"
              "areverse,"
              "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,"
              "areverse,afade=t=in:st=0:d=0.01")
    else:
        af = (f"asetrate={SR}*{k},aresample={SR},atempo={1.0 / k},"
              "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,"
              "areverse,"
              "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,"
              "areverse,afade=t=in:st=0:d=0.01")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", src,
           "-ac", "1", "-ar", str(SR), "-af", af,
           "-c:a", "pcm_s16le", dst]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[:400])


def normalize(path):
    """把整条按峰值缩放到 TARGET_PEAK，返回 (peak_before, dur, rms_after)。"""
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        raw = w.readframes(n)
    import array
    a = array.array("h")
    a.frombytes(raw)
    peak = max((abs(v) for v in a), default=0)
    if peak == 0:
        return 0.0, n / SR, 0.0
    gain = (TARGET_PEAK * 32767.0) / peak
    for i, v in enumerate(a):
        s = int(round(v * gain))
        a[i] = 32767 if s > 32767 else (-32768 if s < -32768 else s)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(a.tobytes())
    peak_after = max((abs(v) for v in a), default=0) / 32768.0
    rms = (sum(float(v) * v for v in a) / max(1, len(a))) ** 0.5 / 32768.0
    return peak / 32768.0, len(a) / SR, rms


def main():
    write = "--write" in sys.argv
    src_dir = "lab/_tts_raw2" if os.path.isdir("lab/_tts_raw2") else "lab/_tts_raw"
    out_dir = "assets/audio/voice" if write else "lab/_tts_post"
    os.makedirs(out_dir, exist_ok=True)
    if write:
        import shutil
        os.makedirs("lab/_voice_backup", exist_ok=True)
        for f in os.listdir("assets/audio/voice"):
            if f.endswith(".wav"):
                shutil.copy2(os.path.join("assets/audio/voice", f),
                             os.path.join("lab/_voice_backup", f))
    tmp_dir = "lab/_tts_post"
    os.makedirs(tmp_dir, exist_ok=True)
    rows, miss = [], []
    for scene in SCENES:
        for i in range(4):
            src = os.path.join(src_dir, f"{scene}_{i}.wav")
            if not os.path.exists(src):
                miss.append(f"{scene}_{i}")
                continue
            dst = os.path.join(tmp_dir, f"{scene}_{i}.wav")
            convert(src, dst, PITCH.get((scene, i), 1.0))
            pk, dur, rms = normalize(dst)
            rows.append((f"{scene}_{i}", pk, dur, rms))
            if write:
                import shutil
                shutil.copy2(dst, os.path.join(out_dir, f"{scene}_{i}.wav"))
    for k, pk, dur, rms in rows:
        print(f"{k:12s} peak_in={pk:5.3f} dur={dur:5.2f}s rms={rms:5.3f}")
    durs = [r[2] for r in rows]
    print(f"COUNT={len(rows)} MISSING={miss}")
    if durs:
        print(f"DUR min={min(durs):.2f} max={max(durs):.2f} total={sum(durs):.1f}s")
    print("WROTE" if write else "DRY-RUN（加 --write 才覆盖 assets/audio/voice）")


if __name__ == "__main__":
    main()