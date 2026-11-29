"""把 `lab/_voice_en_lines.json` 的英文台词同步到权威源 `scripts/l10n_en.gd`。

背景：`en-text` 线改文案时只改 `scripts/l10n_en.gd`（键＝中文原文整串），
配音的对照表 `lab/_voice_en_lines.json` 会漂移，导致「字幕写 Cursed.、音轨念 Uncanny.」。
这个脚本按 `zh` 去权威表里查新英文，写回对照表，并打印变更清单。

用法：
    python lab/_l10n_sync_voice.py            # 只打印报告，不改文件
    python lab/_l10n_sync_voice.py --write    # 写回 lab/_voice_en_lines.json

规则：
  · 查不到的条目**不猜**，列进 MISSING 交给人决定（`a5_road` 甲乙要不同说法那种）。
  · 只改 `en` 字段，其它字段（scene/i/zh/voice/frame）一个不碰。
  · 输出 `CHANGED <key>` 行，供重生成时挑选（`lab/_voice_gen.py --only`）。
"""
import json
import re
import sys

GD = "scripts/l10n_en.gd"
LINES = "lab/_voice_en_lines.json"

# `"中文": "English",` —— 允许行尾逗号，允许 \" 转义
ROW = re.compile(r'^\s*"((?:[^"\\]|\\.)*)"\s*:\s*"((?:[^"\\]|\\.)*)"\s*,?\s*$', re.M)


def load_table(path):
    src = open(path, "r", encoding="utf-8").read()
    tbl = {}
    for m in ROW.finditer(src):
        tbl[m.group(1)] = m.group(2)
    return tbl


def main():
    write = "--write" in sys.argv
    tbl = load_table(GD)
    lines = json.load(open(LINES, "r", encoding="utf-8"))
    changed, same, missing = [], [], []
    for it in lines:
        key = "%s_%d" % (it["scene"], it["i"])
        new = tbl.get(it["zh"])
        if new is None:
            missing.append((key, it["zh"], it["en"]))
        elif new.strip() != it["en"].strip():
            changed.append((key, it["zh"], it["en"], new))
            it["en"] = new
        else:
            same.append(key)
    print("TABLE=%d LINES=%d CHANGED=%d SAME=%d MISSING=%d"
          % (len(tbl), len(lines), len(changed), len(same), len(missing)))
    for key, zh, old, new in changed:
        print("CHANGED %-12s %-24s | %-36s -> %s" % (key, zh, old, new))
    for key, zh, old in missing:
        print("MISSING %-12s %-24s | 保留旧文案：%s" % (key, zh, old))
    if write and changed:
        with open(LINES, "w", encoding="utf-8", newline="\n") as f:
            json.dump(lines, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("WROTE %s" % LINES)
    elif write:
        print("WROTE-NOTHING（没有变更）")
    else:
        print("DRY-RUN（加 --write 才写回）")


if __name__ == "__main__":
    main()