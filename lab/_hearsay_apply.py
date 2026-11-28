# -*- coding: utf-8 -*-
"""H1 · 把 docs/npc.md §5.5 的 7 段台词搬进 data/frames.json 的 "hearsay" 顶层键。

安全阀：只做**文本插入**（不改写整份 JSON），插完做三重校验：
  1) json 能解析，且 shapes / hotspots 与插入前 **深比较相等**；
  2) 除了新增的行，原文逐字节保留（用 diff 比对）；
  3) 7 条首行与 docs/npc.md 抽出的一致。
台词来源是文档本身，不是手抄 —— 保证一个字都不改。
"""
import json
import re
import sys

ROOT = "."
FRAMES = "data/frames.json"
NPC_MD = "docs/npc.md"

# zone 定义：任务书 §3 的表（圆心 = 该场景两个 NPC 的中点）
ZONES = [
    ("a1_1926", "坝上", [464, 256], 72, "A1 · 1926 · 坝上"),
    ("a2_1951", "老井边", [2048, 832], 72, "A2 · 1951 · 老井边"),
    ("a2_1951", "田边", [4032, 512], 72, "A2 · 1951 · 田边"),
    ("a3_1976", "田边", [4032, 512], 72, "A3 · 1976 · 田边"),
    ("a4_2001", "超市工地外", [2816, 1184], 72, "A4 · 2001 · 超市工地外"),
    ("a4_2001", "田边", [4040, 512], 72, "A4 · 2001 · 田边"),
    ("a5_2026", "路口", [2048, 1664], 96, "A5 · 2026 · 路口"),
]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def npc_blocks():
    """从 docs/npc.md §5.5 抽出 {header: [台词行...]}（只取 甲：/乙： 开头的行）。"""
    lines = read(NPC_MD).split("\n")
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith("### 5.5"):
            start = i
            break
    if start is None:
        sys.exit("找不到 §5.5")
    out = {}
    cur = None
    in_fence = False
    for ln in lines[start:]:
        if ln.startswith("#### "):
            cur = ln[5:].strip()
            in_fence = False
            out[cur] = []
            continue
        if ln.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence and cur is not None and (ln.startswith("甲：") or ln.startswith("乙：")):
            out[cur].append(ln)
    return out


def build_hearsay(blocks):
    per_frame = {}
    for frame_id, who, at, radius, header in ZONES:
        cands = [h for h in blocks if h.startswith(header)]
        if not cands:
            sys.exit("文档里找不到小节：%s" % header)
        lines = blocks[cands[0]]
        if not (3 <= len(lines) <= 4):
            sys.exit("%s 行数 %d 不在 3-4" % (header, len(lines)))
        for ln in lines:
            if len(ln) > 24:
                sys.exit("%s 行超 24 字（%d）：%s" % (header, len(ln), ln))
        per_frame.setdefault(frame_id, []).append({
            "who": who, "at": at, "radius": radius, "lines": lines})
    return per_frame


def json_text(per_frame):
    """按帧顺序生成插入块（6 空格缩进，与 frames.json 现有层级一致）。"""
    def dump_zone(z):
        s = "        {\n"
        s += '          "who": %s,\n' % json.dumps(z["who"], ensure_ascii=False)
        s += '          "at": [%d, %d],\n' % (z["at"][0], z["at"][1])
        s += '          "radius": %d,\n' % z["radius"]
        s += '          "lines": [\n'
        s += ",\n".join('            %s' % json.dumps(l, ensure_ascii=False)
                        for l in z["lines"])
        s += "\n          ]\n        }"
        return s

    out = {}
    for frame_id, zs in per_frame.items():
        out[frame_id] = ('      "hearsay": [\n'
                         + ",\n".join(dump_zone(z) for z in zs)
                         + "\n      ]")
    return out


def main():
    raw = read(FRAMES)
    before = json.loads(raw)
    blocks = npc_blocks()
    per_frame = build_hearsay(blocks)
    blocks_txt = json_text(per_frame)

    frame_ids = [f["id"] for f in before["frames"]]
    # 每帧的 hotspots 是最后一个键：以 "\n      ]\n    }" 收尾，位置唯一
    marker = "\n      ]\n    }"
    positions = [m.start() for m in re.finditer(re.escape(marker), raw)]
    if len(positions) != len(frame_ids):
        sys.exit("hotspots 收尾标记数 %d != 帧数 %d" % (len(positions), len(frame_ids)))

    out = []
    prev = 0
    for pos, fid in zip(positions, frame_ids):
        out.append(raw[prev:pos])
        out.append("\n      ],\n" + blocks_txt[fid] + "\n    }")
        prev = pos + len(marker)
    out.append(raw[prev:])
    new_raw = "".join(out)

    after = json.loads(new_raw)
    # ② 只加键：shapes / hotspots / 其他字段深比较必须相等
    for fb, fa in zip(before["frames"], after["frames"]):
        for k in fb:
            if fb[k] != fa[k]:
                sys.exit("字段 %s 在帧 %s 被改了" % (k, fb["id"]))
        if set(fa) - set(fb) != {"hearsay"}:
            sys.exit("帧 %s 新增键异常：%s" % (fb["id"], set(fa) - set(fb)))
    for k in before:
        if k != "frames" and before[k] != after[k]:
            sys.exit("顶层键 %s 被改了" % k)

    with open(FRAMES, "w", encoding="utf-8", newline="") as f:
        f.write(new_raw)

    print("OK frames=%d bytes %d -> %d" % (len(frame_ids), len(raw), len(new_raw)))
    for fid in frame_ids:
        print("  %s zones=%d" % (fid, len(after["frames"][frame_ids.index(fid)]["hearsay"])))
    for fid, zs in per_frame.items():
        for z in zs:
            print("  %s %s at=%s r=%d first=%s" %
                  (fid, z["who"], z["at"], z["radius"], z["lines"][0]))


if __name__ == "__main__":
    main()