#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab/_pxaudit.py — 像素精度审计器（ROUND-3 §C）

判据（三条，可机检）:
  A 反锯齿 : 像素颜色不属于该图主色板（每通道容差 ±10）→ 违规
  B 斜线   : 45° 斜边出现 2px 块状台阶（每 2 行跨 2px，K=2 放大遗留，
             在 32px 下读起来就是一条矢量直线）→ 违规。像素画正确画法是
             每行只走 0 或 1px 的 1px 阶梯。
             注：一整条 45° 斜边本身不可能避开「斜率≈1」的滑窗判据（数学上
             必然），所以不把 1px 阶梯当违规，只把 2px 块状台阶当违规；
             严格滑窗的结果仍以 [info] 形式单独统计，不计入违规像素。
             另有 b2 = 内部 1px 宽细斜线连续 >2 步（同样属于矢量感）。
  C 格     : 贴图宽高必须是 32 的整数倍；props/ props2 还须符合
             w*32 x (h*32+32) 的既有约定（文件名 _WxH 与实测尺寸一致）

用法:
  python lab/_pxaudit.py                  全量审计 + 每张违规坐标 + Top20
  python lab/_pxaudit.py --scope props2   只看某一范围
  python lab/_pxaudit.py --verbose        打印每张图的分项计数
  python lab/_pxaudit.py --json OUT       另存机读结果（默认 lab/_shots/_px_audit.json）

输出口径:
  违规像素 = A∪B 的去重像素数；占比 = 违规像素 / 不透明像素。
"""
import argparse
import glob
import json
import os
import shutil
import sys
from collections import Counter, defaultdict

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

TOL = 10          # 主色板容差 ±10（每通道）
MIN_RUN = 3       # 连续 45° 步数 >=3（即“超过 2px”）判违规
ALPHA_SOLID = 128 # 视为不透明的最小 alpha
PAL_MIN_COUNT = 6 # 进入主色板的最小像素数（下限，另按 0.5% 覆盖取大者）

SCOPES = [
    ("props2", "assets/village/props2", True),
    ("props", "assets/village/props", True),
    ("scene", "assets/village/scene", False),
    ("npc", "assets/npc", False),
    ("player", "assets/player", False),
]

RECURSIVE = {"props2": False, "props": False, "scene": False, "npc": False, "player": False}


# ---------------------------------------------------------------- 基础
def load(path):
    im = Image.open(path).convert("RGBA")
    return im


def palette_of(px, w, h):
    """主色板：覆盖 >= max(6, 0.5% 不透明像素) 的颜色。返回 {color: count}, opaque"""
    cnt = Counter()
    opaque = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a >= ALPHA_SOLID:
                cnt[(r, g, b)] += 1
                opaque += 1
    thr = max(PAL_MIN_COUNT, int(round(opaque * 0.005)))
    pal = {c: n for c, n in cnt.items() if n >= thr}
    if not pal:                      # 极小图兜底
        pal = dict(cnt.most_common(8))
    return pal, cnt, opaque


def near_pal(c, pal):
    for p in pal:
        if (abs(c[0] - p[0]) <= TOL and abs(c[1] - p[1]) <= TOL
                and abs(c[2] - p[2]) <= TOL):
            return True
    return False


def aa_pixels(px, w, h, pal):
    out = []
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < ALPHA_SOLID:
                continue
            if not near_pal((r, g, b), pal):
                out.append((x, y))
    return out


def rgbkey(px, x, y, w, h):
    if x < 0 or y < 0 or x >= w or y >= h:
        return None
    r, g, b, a = px[x, y]
    return None if a < ALPHA_SOLID else (r, g, b)


def corner_chains(px, w, h):
    """B1 轮廓 45° 直连检测（判据 B 的主口径）。

    凸角 = 不透明像素，且两条“垂直侧向”邻居都透明（例如左上角：左、上都空）。
    沿 (dx,dy) 把凸角串起来；串长（步数）>=3 即“连续超过 2px 的 45° 直连”。
    正确像素画应出现 1~2 步后换向的阶梯，串长天然被截断。
    """
    out = []
    for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        corners = set()
        for y in range(h):
            for x in range(w):
                if rgbkey(px, x, y, w, h) is None:
                    continue
                if (rgbkey(px, x - dx, y, w, h) is None
                        and rgbkey(px, x, y - dy, w, h) is None):
                    corners.add((x, y))
        for (x, y) in corners:
            if (x - dx, y - dy) in corners:
                continue  # 不是链首
            pts = [(x, y)]
            cx, cy = x, y
            while (cx + dx, cy + dy) in corners:
                cx += dx
                cy += dy
                pts.append((cx, cy))
            if len(pts) >= 2:
                out.append((len(pts) - 1, pts))
    return out


def edge_slope_runs(px, w, h, win=5, lo=0.7, hi=1.35, sustain=4):
    """B1 轮廓 45° 直连检测（判据 B 的主口径）。

    逐行取左右轮廓 a(y)/b(y)；用 5 行滑窗算斜率，|slope| 落在 [0.7,1.35]
    （即接近 1:1）连续 sustain 行以上 → 判为“45° 直连”，正确像素画是
    1~2 步就换向的阶梯，滑窗斜率会立刻掉出区间。
    返回 [(长度px, [(x,y)...])]
    """
    out = []
    for side in ("L", "R"):
        vals = []
        for y in range(h):
            xs = [x for x in range(w) if rgbkey(px, x, y, w, h) is not None]
            vals.append((min(xs), max(xs)) if xs else None)
        y0 = 0
        while y0 < h:
            if vals[y0] is None:
                y0 += 1
                continue
            y1 = y0
            while y1 + 1 < h and vals[y1 + 1] is not None:
                y1 += 1
            idx = 0 if side == "L" else 1
            seq = [vals[k][idx] for k in range(y0, y1 + 1)]
            n = len(seq)
            if n >= win + 1:
                mark = [False] * n
                for i in range(n - win):
                    d = [seq[i + k + 1] - seq[i + k] for k in range(win)]
                    # 逐行步进必须同向且 |delta|<=2（K=2 块状像素画的斜边是 0,2,0,2）
                    if any(abs(v) > 2 for v in d):
                        continue
                    if any(v > 0 for v in d) and any(v < 0 for v in d):
                        continue
                    sl = (seq[i + win] - seq[i]) / float(win)
                    if lo <= abs(sl) <= hi:
                        for k in range(i, i + win + 1):
                            mark[k] = True
                i = 0
                while i < n:
                    if not mark[i]:
                        i += 1
                        continue
                    j = i
                    while j + 1 < n and mark[j + 1]:
                        j += 1
                    if j - i + 1 >= sustain + win:
                        pts = [(seq[k], y0 + k) for k in range(i, j + 1)]
                        out.append((j - i + 1, pts))
                    i = j + 1
            y0 = y1 + 1
    return out


def diag_runs(px, w, h):
    """返回 [(steps, [(x,y)...])]：只统计 1px 宽、同色的 45° 对角连接串。

    1px 宽判据：沿 (dx,dy) 走的同时，两条垂直侧邻 ((x+dx,y),(x,y+dy)) 都不同色。
    """
    runs = []
    seen = set()
    for dx, dy in ((1, 1), (1, -1)):
        for y in range(h):
            for x in range(w):
                if (x, y, dx, dy) in seen:
                    continue
                c = rgbkey(px, x, y, w, h)
                if c is None:
                    continue
                # 侧邻检查（1px 宽）
                if (rgbkey(px, x + dx, y, w, h) == c
                        or rgbkey(px, x, y + dy, w, h) == c):
                    continue
                # 是 chain 的起点吗？
                px_prev, py_prev = x - dx, y - dy
                if 0 <= px_prev < w and 0 <= py_prev < h:
                    cp = rgbkey(px, px_prev, py_prev, w, h)
                    if (cp == c
                            and rgbkey(px, px_prev + dx, py_prev, w, h) != c
                            and rgbkey(px, px_prev, py_prev + dy, w, h) != c):
                        continue  # 不是起点
                # 走
                pts = [(x, y)]
                cx, cy = x, y
                while True:
                    nx, ny = cx + dx, cy + dy
                    if not (0 <= nx < w and 0 <= ny < h):
                        break
                    if rgbkey(px, nx, ny, w, h) != c:
                        break
                    if (rgbkey(px, nx + dx, ny, w, h) == c
                            or rgbkey(px, nx, ny + dy, w, h) == c):
                        break
                    pts.append((nx, ny))
                    seen.add((nx, ny, dx, dy))
                    cx, cy = nx, ny
                seen.add((x, y, dx, dy))
                if len(pts) >= 2:
                    runs.append((len(pts) - 1, pts))
    return runs


def runs_of_row(px, w, y):
    runs = []
    x = 0
    while x < w:
        if px[x, y][3] >= ALPHA_SOLID:
            s = x
            while x < w and px[x, y][3] >= ALPHA_SOLID:
                x += 1
            runs.append((s, x - 1))
        else:
            x += 1
    return runs


def boundary_chains(px, w, h):
    """把逐行不透明 run 串成轮廓链：[[(y, s, e), ...], ...]，按 y 递增。"""
    chains = []
    prev = []
    for y in range(h):
        cur = runs_of_row(px, w, y)
        nxt = []
        taken = set()
        for (s, e) in cur:
            best, bov = None, 0
            for (cid, ps, pe) in prev:
                if cid in taken:
                    continue
                ov = min(e, pe) - max(s, ps) + 1
                if ov > bov:
                    bov, best = ov, cid
            if best is None:
                best = len(chains)
                chains.append([])
            taken.add(best)
            chains[best].append((y, s, e))
            nxt.append((best, s, e))
        prev = nxt
    return [c for c in chains if len(c) >= 3]


def monotone_segments(vals):
    """按变化方向切段（0 变化归入当前段），返回 [(i, j), ...]。"""
    out = []
    n = len(vals)
    i = 0
    while i < n - 1:
        j = i + 1
        sign = 0
        while j < n:
            d = vals[j] - vals[j - 1]
            if d:
                sg = 1 if d > 0 else -1
                if sign == 0:
                    sign = sg
                elif sg != sign:
                    break
            j += 1
        out.append((i, j - 1))
        i = j - 1 if j - 1 > i else i + 1
    return out


def blocky_runs(px, w, h):
    """45° 斜边上的 2px 块状台阶 —— 用户说的「纯粹的矢量直线」。

    props2 由 lab/_mk_furn.py 的 K=2 把 16px 逻辑画布放大成 32px，45° 斜边
    因此变成「每 2 行跨 2px」的块状台阶，32px 下读起来就是一条干净直线。
    像素画正确画法是每行只走 0 或 1px（1px 阶梯）。

    判定：轮廓链的左右边界按方向切段后，段内整体斜率≈1（travel/L ≤ 1）
    且每个非零步长都 ≥2px、至少 2 步 —— 这就是块状台阶。
    """
    out = []
    for ch in boundary_chains(px, w, h):
        for side in (1, 2):
            vals = [r[side] for r in ch]
            for (i, j) in monotone_segments(vals):
                L = j - i
                if L < 3:
                    continue
                travel = abs(vals[j] - vals[i])
                if travel < 4 or travel > L:
                    continue
                nz = [abs(vals[k + 1] - vals[k]) for k in range(i, j)]
                nz = [d for d in nz if d]
                if len(nz) < 2 or min(nz) < 2:
                    continue
                pts = [(ch[k][1] if side == 1 else ch[k][2], ch[k][0])
                       for k in range(i, j + 1)]
                out.append((travel, pts))
    return out


def snap_to_palette(px, w, h, pal):
    """反锯齿/过渡色 → 吸附到最近的主色板色（alpha 不动）。"""
    n = 0
    keys = list(pal)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < ALPHA_SOLID or near_pal((r, g, b), pal):
                continue
            best, bd = keys[0], 1 << 30
            for (pr, pg, pb) in keys:
                d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
                if d < bd:
                    bd, best = d, (pr, pg, pb)
            px[x, y] = (best[0], best[1], best[2], a)
            n += 1
    return n


def is_block_uniform(px, w, h):
    """props2 全部是 K=2 放大（每 2x2 块同色），可无损还原到 16px 逻辑图。"""
    for y in range(0, h - 1, 2):
        for x in range(0, w - 1, 2):
            c = px[x, y]
            if px[x + 1, y] != c or px[x, y + 1] != c or px[x + 1, y + 1] != c:
                return False
    return True


def scale2x(im):
    """Scale2x / EPX：把 2x2 块状图细化成 1px 阶梯，形状与曲率不变。

    每个源像素 P（邻 A=上 B=左 C=右 D=下）展开成 2x2：
      B!=D 且 A!=C 时四个子像素分别取 A/C/B/D 中与对角相同者，否则取 P。
    直边只会被「削掉 1px 角」，斜边则从 2px 块状台阶变成 1px 阶梯。
    """
    w, h = im.size
    lw, lh = w // 2, h // 2
    src = im.load()
    log = [[src[x * 2, y * 2] for x in range(lw)] for y in range(lh)]
    T = (0, 0, 0, 0)

    def g(x, y):
        if 0 <= x < lw and 0 <= y < lh:
            return log[y][x]
        return T

    out = Image.new("RGBA", (lw * 2, lh * 2))
    o = out.load()
    for y in range(lh):
        for x in range(lw):
            p = log[y][x]
            a, b = g(x, y - 1), g(x - 1, y)
            c, d = g(x + 1, y), g(x, y + 1)
            if b != d and a != c:
                e0 = a if a == b else p
                e1 = a if a == c else p
                e2 = b if b == d else p
                e3 = c if c == d else p
            else:
                e0 = e1 = e2 = e3 = p
            o[x * 2, y * 2] = e0
            o[x * 2 + 1, y * 2] = e1
            o[x * 2, y * 2 + 1] = e2
            o[x * 2 + 1, y * 2 + 1] = e3
    return out


def refine_steps(im):
    """把 2px 块状台阶削成 1px 阶梯：只改 alpha，不动任何颜色。

    对每个 16px 逻辑像素（输出里是 2x2 块）：若两个正交邻居都是透明、
    且对角邻居不透明（说明这里是「实心区域的一条斜边」，不是 1~2px 细线），
    就把对应的那个 1px 角削掉。直边不受影响；细线因为对角也透明而被保护。
    """
    w, h = im.size
    lw, lh = w // 2, h // 2
    src = im.load()
    a_log = [[max(src[x * 2, y * 2][3], src[x * 2 + 1, y * 2][3],
                  src[x * 2, y * 2 + 1][3], src[x * 2 + 1, y * 2 + 1][3]) >= ALPHA_SOLID
              for x in range(lw)] for y in range(lh)]

    def op(x, y):
        return 0 <= x < lw and 0 <= y < lh and a_log[y][x]

    out = im.copy()
    px = out.load()
    cuts = 0
    for y in range(lh):
        for x in range(lw):
            if not a_log[y][x]:
                continue
            # 幂等守卫：块内 4 个子像素必须都还不透明。削过角之后块里会出现
            # 透明子像素，再跑一遍就会被这里挡掉，绝不会越削越瘦。
            if (src[x * 2, y * 2][3] < ALPHA_SOLID or src[x * 2 + 1, y * 2][3] < ALPHA_SOLID
                    or src[x * 2, y * 2 + 1][3] < ALPHA_SOLID or src[x * 2 + 1, y * 2 + 1][3] < ALPHA_SOLID):
                continue
            A, B = op(x, y - 1), op(x - 1, y)
            C, D = op(x + 1, y), op(x, y + 1)
            if sum((A, B, C, D)) < 2:
                continue          # 1px 细线（线本身），不削，避免断线
            todo = []
            if not A and not B:
                todo.append((0, 0))
            if not A and not C:
                todo.append((1, 0))
            if not B and not D:
                todo.append((0, 1))
            if not C and not D:
                todo.append((1, 1))
            for (sx, sy) in todo:
                px[x * 2 + sx, y * 2 + sy] = (0, 0, 0, 0)
                cuts += 1
    return out, cuts


def fix_image(path, dry=False):
    """去过渡色 + 2px 块状台阶削成 1px 阶梯。返回统计。"""
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    px = im.load()
    pal, _cnt, _op = palette_of(px, w, h)
    st = {"snap": 0, "left": 0, "right": 0, "rows": 0, "mode": "-"}
    st["snap"] = snap_to_palette(px, w, h, pal)
    if w % 2 == 0 and h % 2 == 0 and is_block_uniform(px, w, h):
        im, cuts = refine_steps(im)
        st["mode"] = "refine"
        st["rows"] = cuts
    else:
        st["mode"] = "palette-only"
    if not dry:
        im.save(path)
    return st, im


def outline_stats(px, w, h):
    """轮廓（不透明邻接透明）用到的颜色数与主描边占比。"""
    edge = []
    for y in range(h):
        for x in range(w):
            if rgbkey(px, x, y, w, h) is None:
                continue
            for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + ax, y + ay
                if not (0 <= nx < w and 0 <= ny < h) or rgbkey(px, nx, ny, w, h) is None:
                    edge.append(rgbkey(px, x, y, w, h))
                    break
    if not edge:
        return 0, 0.0, None
    c = Counter(edge)
    top, n = c.most_common(1)[0]
    return len(c), n / max(1, len(edge)), top


def check_size(path, w, h, is_props):
    """返回 (ok, note)"""
    notes = []
    ok = True
    if w % 32 or h % 32:
        ok = False
        notes.append("非32倍数 %dx%d" % (w, h))
    if is_props:
        base = os.path.basename(path)[:-4]
        parts = base.split("_")[-1]
        if "x" in parts:
            try:
                gw, gh = [int(v) for v in parts.split("x")]
                exp = (gw * 32, gh * 32 + 32)
                if (w, h) != exp:
                    ok = False
                    notes.append("尺寸约定不符 期望%dx%d 实测%dx%d" % (exp[0], exp[1], w, h))
            except ValueError:
                pass
    return ok, "; ".join(notes)


# ---------------------------------------------------------------- 单张
def audit_one(path, is_props):
    im = load(path)
    w, h = im.size
    px = im.load()
    pal, cnt, opaque = palette_of(px, w, h)
    aa = aa_pixels(px, w, h, pal)
    r1 = blocky_runs(px, w, h)        # 2px 块状台阶（K=2 遗留，可执行判据②）
    r2 = diag_runs(px, w, h)          # 1px 细斜线（判据②原始解读）
    r3 = edge_slope_runs(px, w, h)    # 严格 45° 滑窗：仅 informational
    b1 = sorted({(x, y) for steps, pts in r1 for (x, y) in pts})
    b2 = sorted({(x, y) for steps, pts in r2 if steps >= MIN_RUN for (x, y) in pts})
    s45 = sorted({(x, y) for steps, pts in r3 for (x, y) in pts})
    runs = r1 + r2
    diag_v = sorted(set(b1) | set(b2))
    max45 = max([s for s, _ in r3], default=0)
    bad = set(aa) | set(diag_v)
    ec, eshare, ecol = outline_stats(px, w, h)
    sok, snote = check_size(path, w, h, is_props)
    worst = max([s for s, _ in runs], default=0)
    return {
        "path": path.replace("\\", "/"),
        "name": os.path.basename(path),
        "w": w, "h": h,
        "colors": len(cnt),
        "palette": len(pal),
        "opaque": opaque,
        "aa_px": len(aa),
        "b1_px": len(b1),
        "b2_px": len(b2),
        "s45_px": len(s45),
        "diag_px": len(diag_v),
        "diag_runs": sum(1 for s, _ in runs if s >= MIN_RUN),
        "worst_run": worst,
        "max45": max45,
        "bad_px": len(bad),
        "bad_ratio": (len(bad) / opaque) if opaque else 0.0,
        "bad_coords": sorted(bad, key=lambda p: (p[1], p[0])),
        "aa_coords": aa,
        "diag_coords": diag_v,
        "size_ok": sok,
        "size_note": snote,
        "edge_colors": ec,
        "edge_share": eshare,
        "edge_top": ecol,
    }


def viz(results, out, n=12, zoom=4, cols=6):
    """违规可视化：Top N 张排成网格，违规像素描洋红。"""
    from PIL import ImageDraw
    rows = sorted([r for r in results if r["bad_px"] > 0], key=lambda r: -r["bad_px"])[:n]
    if not rows:
        print("viz: 无违规")
        return
    cellw = max(r["w"] for r in rows) * zoom + 8
    cellh = max(r["h"] for r in rows) * zoom + 8
    cols = min(cols, len(rows))
    nrow = (len(rows) + cols - 1) // cols
    sheet = Image.new("RGBA", (cellw * cols, cellh * nrow), (24, 24, 30, 255))
    d = ImageDraw.Draw(sheet)
    for i, r in enumerate(rows):
        im = load(r["path"])
        big = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        ox = (i % cols) * cellw + 4
        oy = (i // cols) * cellh + 4
        sheet.alpha_composite(big, (ox, oy))
        for (x, y) in r["bad_coords"]:
            d.rectangle([ox + x * zoom, oy + y * zoom, ox + x * zoom + zoom - 1,
                         oy + y * zoom + zoom - 1], outline=(255, 0, 200, 255))
        d.text((ox + 1, oy + 1), r["name"][:22], fill=(255, 255, 255, 255))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    print("viz ->", out)


# ---------------------------------------------------------------- 修复
BACKUP_DIR = "lab/_shots/_pxorig"
PROPS2 = "assets/village/props2"


def do_fix(args):
    """对 props2 里违规的图：去过渡色 + 块状台阶改 1px 阶梯。"""
    names = [n for n in args.only.split(",") if n] if args.only else []
    files = sorted(glob.glob(PROPS2 + "/*.png"))
    tot = {"snap": 0, "px": 0, "rows": 0, "files": 0, "bad0": 0, "bad1": 0}
    os.makedirs(BACKUP_DIR, exist_ok=True)
    for f in files:
        name = os.path.basename(f)
        if names and name not in names:
            continue
        before = audit_one(f, True)
        if before["bad_px"] == 0 and before["size_ok"]:
            continue
        bk = os.path.join(BACKUP_DIR, name)
        if not os.path.exists(bk):
            shutil.copyfile(f, bk)
        st, _im = fix_image(f)
        after = audit_one(f, True)
        tot["files"] += 1
        tot["snap"] += st["snap"]
        tot["px"] += st["left"] + st["right"]
        tot["rows"] += st["rows"]
        tot["bad0"] += before["bad_px"]
        tot["bad1"] += after["bad_px"]
        print("  %-32s bad %3d -> %-3d  (aa %3d->%-3d b1 %3d->%-3d b2 %2d->%-2d)  "
              "snap=%d mode=%s blocks=%d"
              % (name, before["bad_px"], after["bad_px"],
                 before["aa_px"], after["aa_px"], before["b1_px"], after["b1_px"],
                 before["b2_px"], after["b2_px"], st["snap"], st["mode"], st["rows"]))
    print("PX_FIX_DONE files=%d bad_px %d -> %d  snap=%d edge_px=%d rows=%d"
          % (tot["files"], tot["bad0"], tot["bad1"], tot["snap"], tot["px"], tot["rows"]))


def beforeafter(names, out, zoom=6, cols=3, gap=10):
    """改前 / 改后 对比条（放大 zoom 倍，before 在上、after 在下）。"""
    from PIL import ImageDraw
    tiles = []
    for name in names:
        pa = os.path.join(BACKUP_DIR, name)
        pb = os.path.join(PROPS2, name)
        if not os.path.exists(pa) or not os.path.exists(pb):
            print("  skip", name)
            continue
        tiles.append((name, Image.open(pa).convert("RGBA"),
                      Image.open(pb).convert("RGBA")))
    if not tiles:
        print("beforeafter: 没有可用的改前备份")
        return
    cw = max(t[1].width for t in tiles) * zoom + 16
    chh = max(t[1].height for t in tiles) * zoom * 2 + 40 + gap
    cols = min(cols, len(tiles))
    nrow = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGBA", (cw * cols, chh * nrow), (18, 18, 24, 255))
    d = ImageDraw.Draw(sheet)
    for i, (name, a, b) in enumerate(tiles):
        ox = (i % cols) * cw + 8
        oy = (i // cols) * chh + 14
        la = a.resize((a.width * zoom, a.height * zoom), Image.NEAREST)
        lb = b.resize((b.width * zoom, b.height * zoom), Image.NEAREST)
        d.text((ox, oy - 10), "BEFORE " + name, fill=(255, 190, 90, 255))
        sheet.alpha_composite(la, (ox, oy))
        oy2 = oy + la.height + gap + 12
        d.text((ox, oy2 - 10), "AFTER  " + name, fill=(120, 240, 140, 255))
        sheet.alpha_composite(lb, (ox, oy2))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    print("beforeafter ->", out, sheet.size)


# ---------------------------------------------------------------- 报告
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scope", default="all")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--json", default="lab/_shots/_px_audit.json")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--viz", default="", help="违规可视化输出路径（如 lab/_shots/_px_bad.png）")
    ap.add_argument("--viz-n", type=int, default=12)
    ap.add_argument("--fix", action="store_true", help="修 props2 违规图")
    ap.add_argument("--only", default="", help="只处理这些文件名（逗号分隔）")
    ap.add_argument("--beforeafter", default="")
    ap.add_argument("--ba-names", default="", help="对比图里的文件名（逗号分隔）")
    args = ap.parse_args()

    if args.fix:
        do_fix(args)
        return
    if args.beforeafter:
        names = [n for n in args.ba_names.split(",") if n]
        beforeafter(names, args.beforeafter)
        return

    results = []
    for name, d, is_props in SCOPES:
        if args.scope not in ("all", name):
            continue
        files = sorted(glob.glob(d + "/*.png"))
        if RECURSIVE.get(name):
            files = sorted(set(files + glob.glob(d + "/**/*.png", recursive=True)))
        if not files:
            continue
        print("\n=== %s  (%d 张)" % (d, len(files)))
        scope_rows = []
        for f in files:
            r = audit_one(f, is_props)
            scope_rows.append(r)
            results.append(r)
        bad = [r for r in scope_rows if r["bad_px"] > 0 or not r["size_ok"]]
        print("    违规张数 %d / %d   违规像素合计 %d"
              % (len(bad), len(scope_rows), sum(r["bad_px"] for r in scope_rows)))
        print("    反锯齿像素 %d   斜线像素 %d（直边 %d / 细线 %d）  尺寸违规 %d"
              % (sum(r["aa_px"] for r in scope_rows),
                 sum(r["diag_px"] for r in scope_rows),
                 sum(r["b1_px"] for r in scope_rows),
                 sum(r["b2_px"] for r in scope_rows),
                 sum(1 for r in scope_rows if not r["size_ok"])))
        print("    [info] 严格 45° 滑窗命中 %d 像素（45° 斜边数学上不可避免，不计违规）"
              % sum(r["s45_px"] for r in scope_rows))
        for r in bad:
            print("    - %-34s %3dx%-3d bad=%-4d (%5.2f%%) aa=%-3d b1=%-3d b2=%-3d %s"
                  % (r["name"], r["w"], r["h"], r["bad_px"], r["bad_ratio"] * 100,
                     r["aa_px"], r["b1_px"], r["b2_px"],
                     "" if r["size_ok"] else "[SIZE " + r["size_note"] + "]"))
            for (x, y) in r["bad_coords"][:10]:
                print("        (%d,%d)" % (x, y))
        if args.verbose:
            for r in scope_rows:
                print("    . %-34s colors=%-3d pal=%-2d edge=%-2d share=%.2f"
                      % (r["name"], r["colors"], r["palette"], r["edge_colors"], r["edge_share"]))

    print("\n=== Top %d（按违规像素数）" % args.top)
    for r in sorted(results, key=lambda r: -r["bad_px"])[:args.top]:
        print("  %-34s %-8s bad=%-4d %5.2f%%  aa=%-3d b1=%-3d b2=%-3d colors=%d"
              % (r["name"], os.path.dirname(r["path"]).split("/")[-1],
                 r["bad_px"], r["bad_ratio"] * 100, r["aa_px"], r["b1_px"], r["b2_px"],
                 r["colors"]))

    tot = len(results)
    totbad = sum(1 for r in results if r["bad_px"] > 0 or not r["size_ok"])
    print("\nPX_AUDIT_DONE files=%d bad_files=%d bad_px=%d aa_px=%d diag_px=%d size_bad=%d"
          % (tot, totbad, sum(r["bad_px"] for r in results),
             sum(r["aa_px"] for r in results), sum(r["diag_px"] for r in results),
             sum(1 for r in results if not r["size_ok"])))

    if args.json:
        os.makedirs(os.path.dirname(args.json), exist_ok=True)
        slim = []
        for r in results:
            d = dict(r)
            d["bad_coords"] = d["bad_coords"][:400]
            d["aa_coords"] = d["aa_coords"][:400]
            d["diag_coords"] = d["diag_coords"][:400]
            d.pop("edge_top", None)
            slim.append(d)
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(slim, fh, ensure_ascii=False, indent=1)
        print("json ->", args.json)

    if args.viz:
        viz(results, args.viz, n=args.viz_n)


if __name__ == "__main__":
    main()