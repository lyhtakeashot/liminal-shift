#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成英文配音的原始件（24 条），交给 lab/_voice_en_post.py 后处理。

**音色按「说话人」分配，不是按场景**（2026-11-29 lead 定案）。台词表
`lab/_voice_en_lines.json` 里的 `voice` 字段是旧的「一场景一个音色」，
**不再使用**——表里的文案一个字都不改，只用它的 `scene` / `i` / `en`。

    zone 人物              A（偶数 i）     B（奇数 i）
    a1_bang  W1/W2 农妇     温柔女声        电商直播女
    a2_well  W1/W2          温柔女声        电商直播女
    a3_field W1/W2          温柔女声        电商直播女
    a2_field M1/M2 农人     沉稳男声        老年男声
    a4_site  M1/M2          沉稳男声        老年男声
    a5_road  W3 老妇/M3 老汉 老年女声        老年男声

为什么必须分：一个场景里甲乙同音色，旁听台词就变成自问自答；a5_road 的
「Uncanny.」两条曾经字节完全相同（同一文本 + 同一音色 = 同一段音频）。
`_mdtest/l10n_voice_check.gd` 的 L6 现在硬性检查「同 zone 内 A/B md5 不同
且 F0 中位数相对差 ≥8%」。

⚠️ 送进 TTS 前必须剥掉 `A:` / `B:` 前缀：bailian_tts 会把前缀当正文念出来
（实测 `"B: Fair enough."` 1.60s 且 0.44s 处有 274ms 停顿；去掉前缀 1.04s 无停顿）。

用法：
    python lab/_voice_gen.py                    # 24 条全生
    python lab/_voice_gen.py --only a5_road     # 只生某几个 zone（逗号分隔）
    python lab/_voice_gen.py --dry              # 只打印要送什么文本/音色

产物：lab/_tts_en/<scene>_<i>.wav（24kHz 单声道，未后处理）
"""
import argparse
import json
import os
import re
import subprocess
import sys

QWEN = r"D:\Documents\deepseek-harness\default-workspace\qwen-media.mjs"
OUT_DIR = "lab/_tts_en"
LOG = "lab/_tts_gen.log"
PREFIX_RE = re.compile(r"^[AB]:\s*")

# 场景 -> (A 的音色, B 的音色)
VOICE_MAP = {
    "a1_bang": ("温柔女声", "电商直播女"),
    "a2_well": ("温柔女声", "电商直播女"),
    "a3_field": ("温柔女声", "电商直播女"),
    "a2_field": ("沉稳男声", "老年男声"),
    "a4_site": ("沉稳男声", "老年男声"),
    "a5_road": ("老年女声", "老年男声"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="只生这些 zone（逗号分隔）")
    ap.add_argument("--keys", default="", help="只生这些行（`scene_i` 逗号分隔，优先于 --only）")
    ap.add_argument("--dry", action="store_true", help="只打印，不调用 TTS")
    a = ap.parse_args()

    only = [s.strip() for s in a.only.split(",") if s.strip()]
    keys = [s.strip() for s in a.keys.split(",") if s.strip()]
    os.makedirs(OUT_DIR, exist_ok=True)
    lines = json.load(open("lab/_voice_en_lines.json", encoding="utf-8"))

    todo, fails = [], []
    for ln in lines:
        scene, i = ln["scene"], int(ln["i"])
        key = "%s_%d" % (scene, i)
        if keys and key not in keys:
            continue
        if only and scene not in only:
            continue
        if scene not in VOICE_MAP:
            fails.append("%s_%d(场景没配音色)" % (scene, i))
            continue
        voice = VOICE_MAP[scene][0 if i % 2 == 0 else 1]
        text = PREFIX_RE.sub("", ln["en"]).strip()
        todo.append((key, text, voice))

    print("PLAN %d 条" % len(todo))
    for key, text, voice in todo:
        print("  %-12s %-6s %s" % (key, voice, text))
    if a.dry:
        return 0

    with open(LOG, "w", encoding="utf-8") as log:
        for key, text, voice in todo:
            out = os.path.abspath(os.path.join(OUT_DIR, key + ".wav"))
            log.write("== %s %s\n" % (key, voice))
            log.flush()
            r = subprocess.run(
                ["node", QWEN, "tts", text, "--voice", voice, "--out", out],
                stdout=log, stderr=subprocess.STDOUT,
                # 沙箱里给子进程接管道有时 EPERM，直接写文件最稳
            )
            ok = r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 1000
            print("%s %-12s %-6s %s" % ("OK  " if ok else "FAIL", key, voice, text))
            sys.stdout.flush()
            if not ok:
                fails.append(key)

    print("GEN_DONE fails=%s" % (fails if fails else "无"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())