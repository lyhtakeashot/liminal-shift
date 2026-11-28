import sys, re
sys.stdout.reconfigure(encoding="utf-8")

# ---------- 1) PROMPT-art-music-gen.md：§2 不再放提示词，只放指针 ----------
p = "docs/PROMPT-art-music-gen.md"
t = open(p, encoding="utf-8").read()
start = t.index("## §2 立绘：6 张（复制整段，一段一张）")
end = t.index("## §3 封面")
new_sec = """## §2 立绘：6 张 → **不在本文件，看 `docs/PROMPT-npc-art-gen.md` §3**

⚠️ **本文件曾经在这里重复放了一份六段提示词，2026-11-27 已删除。**
原因：同一批提示词存在两份副本，我在权威那份里改前缀（加 chibi 硬约束）时，本文件这份没跟着变，
导致你复制到的是旧版。**现在立绘只有一份提示词，就是下面这个文件，不要再找别的：**

> **`docs/PROMPT-npc-art-gen.md` → §3「六段提示词（每段整段复制）」**

那里面已经包含：模型（`qwen-image-3.0`）、尺寸 **2048×2048**（平台唯一正方档）、
「智能改写」必须关、参考图**留空**、负面词、seed 42、chibi 比例硬约束、以及每张跑完的六条自检。

"""
t = t[:start] + new_sec + t[end:]

# 交付表里的旧文件名 → 游戏真正读的 <id>.png
t = t.replace(
    "| 立绘图 | `assets/npc_raw/`（新建目录，**已 gitignore**） | `w1_farmer_wife_a.png`、`w2_farmer_wife_b.png`、`m1_farmer_old.png`、`m2_farmer_mid.png`、`w3_old_lady_2026.png`、`m3_young_man_2026.png` |",
    "| 立绘图 | `assets/npc_raw/`（新建目录，**已 gitignore**） | **随便命名**，丢进去就行，我负责改名/抠图/降采样成 `assets/npc/<id>.png`（游戏只读这个路径） |")
open(p, "w", encoding="utf-8", newline="\n").write(t)
print("art-music §2 rewritten, len=", len(t))

# ---------- 2) PROMPT-npc-art-gen.md：第 55 行那句旧前缀描述 ----------
p2 = "docs/PROMPT-npc-art-gen.md"
t2 = open(p2, encoding="utf-8").read()
old = "六段提示词里每次都有这串：`pixel art sprite, 16-bit era ... hard pixel edges, no anti-aliasing, no dithering gradients`。"
new = "六段提示词里每次都有这串（2026-11-27 v5 起）：`chibi pixel art sprite, 16-bit era ... SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height ... hard pixel edges, no anti-aliasing, no dithering gradients`。"
print("npc-art line55 found:", t2.count(old))
t2 = t2.replace(old, new)
open(p2, "w", encoding="utf-8", newline="\n").write(t2)
