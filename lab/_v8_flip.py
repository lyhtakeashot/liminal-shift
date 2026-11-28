# V8 第三轮：算「a4 位X 的墙格 → a5 位X 的墙格」有多少格会从「可站」变成「实体」。
# phasing_check 的 PAIR_3_4_BLOCKED 就是统计这个方向（上一帧可站 ∧ 目标帧实体），
# 容差 320，V8 前基线 295。逐帧换房型必然让 3 条位各贡献一些翻面，本脚本用
# 与 HouseShape.grid_of() 完全相同的规则（wing 内缩 1 格为室内，四邻有室内 = 墙）
# 枚举所有 (a4 建筑, a5 建筑) 组合，挑总和最小的排布。
import itertools
import io
import json

LOT_W, LOT_H = 12, 7

# 每个候选建筑：源房屋 lot[w,h] 与 wings（来自 _ref/houses/houses_data.json）
CANDS = {
    # a4（2001）真实存在
    "market_a4":   ((41, 27), [[0, 0, 42, 28]]),
    "shen_a4":     ((35, 35), [[2, 2, 32, 13], [2, 22, 32, 12], [2, 2, 9, 32],
                               [25, 2, 9, 32], [10, 10, 5, 17], [22, 10, 5, 17]]),
    "zhou_a4":     ((21, 10), [[0, 0, 19, 11]]),
    "zheng_a4":    ((19, 12), [[0, 0, 15, 11]]),
    # a5（2026）真实存在
    "market_a5":   ((41, 27), [[0, 0, 42, 28]]),
    "shen_a5":     ((35, 35), [[2, 2, 32, 13], [2, 22, 32, 12], [2, 2, 9, 32],
                               [25, 2, 9, 32], [10, 10, 5, 17], [22, 10, 5, 17]]),
    "toyshop_a5":  ((20, 19), [[0, 4, 21, 16]]),
    "school_a5":   ((37, 29), [[0, 0, 38, 30]]),
}


def scale_wings(src_lot, src_wings):
    sx = float(LOT_W) / float(src_lot[0] + 1)
    sy = float(LOT_H + 1) / float(src_lot[1] + 2)
    out = []
    for w in src_wings:
        x = int(round(w[0] * sx))
        y = int(round(w[1] * sy))
        ww = max(1, int(round(w[2] * sx)))
        hh = max(1, int(round(w[3] * sy)))
        ww = min(ww, LOT_W - x)
        hh = min(hh, LOT_H - y)
        out.append([x, y, ww, hh])
    return out


def ring(wings):
    """与 HouseShape.grid_of 同规则：室内 = 每个 wing 内缩 1 格；墙 = 四邻有室内。"""
    interior = set()
    for (x, y, w, h) in wings:
        for j in range(y + 1, y + h - 1):
            for i in range(x + 1, x + w - 1):
                interior.add((i, j))
    walls = set()
    for (i, j) in itertools.product(range(LOT_W), range(LOT_H)):
        if (i, j) in interior:
            continue
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (i + d[0], j + d[1]) in interior:
                walls.add((i, j))
                break
    return walls


R = {}
W = {}
for k, (lot, wings) in CANDS.items():
    sw = scale_wings(lot, wings)
    W[k] = sw
    R[k] = ring(sw)

A4 = ["market_a4", "shen_a4", "zhou_a4", "zheng_a4"]
A5 = ["market_a5", "shen_a5", "toyshop_a5", "school_a5"]

lines = ["缩放后的 wings（lot 12x7）："]
for k in CANDS:
    lines.append("  %-11s %s  墙格=%d" % (k, json.dumps(W[k]), len(R[k])))
lines.append("")
lines.append("翻面格数矩阵（行=a4 建筑，列=a5 建筑，值 = a5 墙格中 a4 里可站的格数）：")
lines.append("            " + " ".join("%12s" % c for c in A5))
for a in A4:
    row = ["%-11s" % a]
    for b in A5:
        row.append("%12d" % len(R[b] - R[a]))
    lines.append(" ".join(row))
lines.append("")

# 枚举三个位的有序分配（每个位取一个 a4 建筑 + 一个 a5 建筑，各自不重复）
best = []
for perm4 in itertools.permutations(A4, 3):
    for perm5 in itertools.permutations(A5, 3):
        cost = sum(len(R[b] - R[a]) for a, b in zip(perm4, perm5))
        best.append((cost, perm4, perm5))
best.sort()
lines.append("最省的 8 种排布（位A / 位B / 位C，翻面合计 = 加在 295 基线上）：")
for cost, p4, p5 in best[:8]:
    lines.append("  +%-3d  a4=%s  a5=%s" % (cost, " / ".join(p4), " / ".join(p5)))

io.open("lab/_v8_flip_out.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("FLIP_MATRIX OK best=+%d" % best[0][0])
for cost, p4, p5 in best[:5]:
    print("  +%-3d a4=%s  a5=%s" % (cost, "/".join(p4), "/".join(p5)))