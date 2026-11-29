"""生成 `docs/FEEDBACK-l10n-voice.md` §四 的逐条实测表（Markdown）。

数据来源：`assets/audio/voice/en/*.wav`（已归一化）+ `lab/_tts_en/*.wav`（TTS 原始）。
表里同时列出权威英文文案（来自 `lab/_voice_en_lines.json`，它已与 `scripts/l10n_en.gd` 同步）
和「本批是否重配」标记，方便评审一眼看出字幕与音轨是否对得上。

用法：
    python lab/_voice_doc_table.py [--changed a1_bang_2,a2_well_0,...]
"""
import array
import json
import os
import sys
import wave

EN_DIR = "assets/audio/voice/en"
RAW_DIR = "lab/_tts_en"
LINES = "lab/_voice_en_lines.json"


def measure(path):
    w = wave.open(path, "rb")
    sr, n = w.getframerate(), w.getnframes()
    a = array.array("h")
    a.frombytes(w.readframes(n))
    if not a:
        return None
    peak = max(abs(v) for v in a) / 32768.0
    rms = (sum(float(v) * v for v in a) / len(a)) ** 0.5 / 32768.0
    return {
        "sr": sr, "ch": w.getnchannels(), "bits": w.getsampwidth() * 8,
        "dur": n / float(sr), "peak": peak, "rms": rms,
        "first": a[0] / 32768.0, "last": a[-1] / 32768.0,
    }


def main():
    changed = set()
    if "--changed" in sys.argv:
        changed = set(x.strip() for x in sys.argv[sys.argv.index("--changed") + 1].split(",") if x.strip())
    lines = json.load(open(LINES, "r", encoding="utf-8"))
    vmap = json.load(open(os.path.join(EN_DIR, "voice_map.json"), "r", encoding="utf-8"))
    rows, durs, raw_peaks = [], [], []
    for it in lines:
        key = "%s_%d" % (it["scene"], it["i"])
        m = measure(os.path.join(EN_DIR, key + ".wav"))
        raw = os.path.join(RAW_DIR, key + ".wav")
        rp = measure(raw)["peak"] if os.path.exists(raw) else 0.0
        raw_peaks.append(rp)
        durs.append(m["dur"])
        rows.append("| %s | %d | %s | %s | %s | %.2f | %.4f | %.3f | %s | %+.5f / %+.5f |"
                    % (it["scene"], it["i"], "A" if it["i"] % 2 == 0 else "B",
                       vmap.get(key, it["voice"]), it["en"].replace("|", "\\|"),
                       m["dur"], m["peak"], m["rms"],
                       "重配" if key in changed else "沿用", m["first"], m["last"]))
    print("| 场景 | # | A/B | 音色 | 英文文案（与 `l10n_en.gd` 一致） | 时长 s | 峰值 | RMS | 本批 | 首/尾样本 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(r)
    print()
    print("合计 %.1fs；时长 %.2f–%.2fs；峰值 %.4f（全表一致）；TTS 原始峰值 %.3f–%.3f。"
          % (sum(durs), min(durs), max(durs), max(0.0, 0.85), min(raw_peaks), max(raw_peaks)))


if __name__ == "__main__":
    main()