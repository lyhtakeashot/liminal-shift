#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_detail.py — 家具贴图「1px 材质细节通道」（furn-art2 / 2026-11-30）

背景：`_mk_furn.py` 的模板在 K=2 的**半尺寸逻辑画布**上作画、再 2 倍放大，于是
最细特征是 2x2 块、大平面全是平色、没有结构线 —— 观感是「16px 精度」而不是 32px
（用户实测反馈「纯粹色块，精度也不像 32px」）。本通道把「结构信息」补在**全分辨率**
（1 真实像素）上，不重画轮廓：

  1) refine_alpha : 2px 块状斜台阶 → 1px 阶梯（只改 alpha；凸角须有对角邻居才削，
                    所以 1px 细线、空心画框的角不会被啃出缺口）
  2) 材质通道     : 按「同色连通域」找大面，在**面内**补结构线（板缝/木纹/木节/
                    金属高光/折痕/麻点/煤渣点）。落笔前逐一校验该像素仍是原底色，
                    所以粉笔字、纸格、书本脊这类装饰永远不被覆盖
  3) palette_guard: 低于审计阈值（>=6 且 >=0.5% 不透明像素）的颜色吸附到最近高频色
                    ⇒ `lab/_pxaudit.py` 的 aa_px 恒为 0

材质画法（对应任务书 §3）：
  wood   木/漆/板条 —— 长边方向 1~3 条 1px 板缝（间距 5~9px 不等、同色系暗一档）；
                       缝间 2~4 块 2~4px 短木纹刮痕 + 1 个 1~2px 木节（暗两档）；
                       受光边（横向面取上沿、竖向面取左沿）压 1 条 1px 亮线。
  metal  金属 —— 左沿 1px 亮高光、右沿 1px 冷暗面、1~2 道 1px 横向接缝、铆钉 2 粒。
  cloth  布/纸 —— 上沿 1px 内收阴影 + 1~2 条长短错开的 1px 折痕（亮暗成对）。
  stone  石/灰泥 —— 3~5 个不等距 1px 麻点（暗一档），不排队。
  dark   深色面板（黑板）—— 2~3 条长短不一的 1px 淡擦痕（比底色亮一档）。
  cinder 煤渣跑道 —— 砖红底 + 4 个稀疏 1px 深点 + **单侧** 1px 浅色分道线
                     （固定列，tile 平铺时自动连成整条线，不做对称十字）。

纪律：不改尺寸、不改文件名；除 refine_alpha 的 1px 削角外不动轮廓。
"""

ALPHA_SOLID = 128


# ------------------------------------------------------------------ 颜色小工具
def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def hist(px, w, h):
    """不透明像素的颜色直方图 {rgb3: 计数}。"""
    cnt = {}
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if p[3] >= ALPHA_SOLID:
                k = p[:3]
                cnt[k] = cnt.get(k, 0) + 1
    return cnt


def ramp(cnt):
    """按亮度排序的 [(rgb, count)]，暗 → 亮。"""
    return sorted(cnt.items(), key=lambda kv: lum(kv[0]))


def same_hue(a, b, cos_min=0.99):
    """a/b 是不是「同一种材质的深/浅两档」。

    只看亮度不够：黑板的暗蓝灰 #2E323E 比木框 #5A4226 暗，但它俩不是一种材质，
    拿它当木板缝会在黑板上画出一条棕色横线（实测踩过）。这里用 RGB 方向的
    余弦相似度判色相是否一致 —— 同色系深浅只差亮度，方向几乎不变。
    """
    na = sum(x * x for x in a) ** 0.5
    nb = sum(x * x for x in b) ** 0.5
    if na < 1e-6 or nb < 1e-6:
        return False
    dot = sum(a[i] * b[i] for i in range(3))
    if dot / (na * nb) < cos_min:
        return False
    # 单调性：变亮就三通道都不减，变暗就三通道都不增（排除「R 升 B 降」这种换色）
    if lum(b) > lum(a):
        return all(b[i] >= a[i] for i in range(3))
    return all(b[i] <= a[i] for i in range(3))


def shade(c, k):
    """按比例压暗/提亮（k<1 压暗）。没有现成的同色系档位时用它合成一档，
    保证「同色系深浅 8~12%」这条美术纪律。"""
    out = tuple(max(0, min(255, int(round(c[i] * k)))) for i in range(3))
    return out if out != c[:3] else None


def tone(cnt, base, dark=True, lo=6, hi=72, mix=True):
    """base 的「暗/亮一档」**同色系**颜色；没有就合成一档（mix=True）。

    太近（<lo）等于没画、太远（>hi）就是换了材质，两者都不接受。
    """
    bl = lum(base)
    best, bestd = None, 1e9
    for c in cnt:
        if c == base or not same_hue(base, c):
            continue
        d = bl - lum(c) if dark else lum(c) - bl
        if lo <= d <= hi and d < bestd:
            best, bestd = c, d
    if best is None and mix:
        k = 1.0 - (lo + 6) / 255.0 if dark else 1.0 + (lo + 6) / 255.0
        return shade(base, k)
    return best


def tone2(cnt, base, dark=True, lo=20, hi=130):
    """暗/亮「两档」（木节、煤渣点用）：同色系里离 base 最远的那一档。"""
    bl = lum(base)
    best, bestd = None, -1
    for c in cnt:
        if c == base or not same_hue(base, c):
            continue
        d = bl - lum(c) if dark else lum(c) - bl
        if lo <= d <= hi and d > bestd:
            best, bestd = c, d
    return best


# ------------------------------------------------------------------ 同色连通域
class Region(object):
    __slots__ = ("c", "area", "x0", "x1", "y0", "y1", "rows", "cols")

    def __init__(self, c, pts):
        self.c = c
        self.area = len(pts)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        self.x0, self.x1 = min(xs), max(xs)
        self.y0, self.y1 = min(ys), max(ys)
        self.rows = {}          # y -> (xa, xb) 该行实际覆盖范围
        self.cols = {}          # x -> (ya, yb)
        for (x, y) in pts:
            r = self.rows.get(y)
            self.rows[y] = (x, x) if r is None else (min(r[0], x), max(r[1], x))
            q = self.cols.get(x)
            self.cols[x] = (y, y) if q is None else (min(q[0], y), max(q[1], y))

    @property
    def pw(self):
        return self.x1 - self.x0 + 1

    @property
    def ph(self):
        return self.y1 - self.y0 + 1

    @property
    def horiz(self):
        """长边在水平方向 ⇒ 板缝走横向。"""
        return self.pw >= self.ph

    @property
    def solid(self):
        """填充率：实心块≈1，斜管/细框远小于 1。

        细长斜面（自行车车架那种 1px 斜管）如果按「沿长边画板缝」去画，
        每一行只有 1~2px 跨度，逐行错位就画出 45° 同色斜串 —— 正是
        `_pxaudit.py` 的 b2 diag 判据。所以只给实心面加细节。
        """
        return self.area / float(self.pw * self.ph)

    def span(self, y):
        """该行实际覆盖的 x 范围；这一行没有本区域的像素返回 None。

        不能用 (x0, x1) 兜底：边框这类「口」字形区域 bbox 很大、中间是空的，
        兜底会把板缝横穿到左右两条竖边上（黑板内框那圈阴影被画成断续 2px 点）。
        """
        return self.rows.get(y)

    def vspan(self, x):
        return self.cols.get(x)


def regions(px, w, h, min_area=50):
    """按颜色 + 4 邻接切连通域，返回面积 >= min_area 的 Region（大面优先）。"""
    seen = bytearray(w * h)
    out = []
    for sy in range(h):
        for sx in range(w):
            i0 = sy * w + sx
            if seen[i0]:
                continue
            seen[i0] = 1
            p = px[sx, sy]
            if p[3] < ALPHA_SOLID:
                continue
            c = p[:3]
            pts = [(sx, sy)]
            stack = [(sx, sy)]
            while stack:
                cx, cy = stack.pop()
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        j = ny * w + nx
                        if not seen[j]:
                            q = px[nx, ny]
                            if q[3] >= ALPHA_SOLID and q[:3] == c:
                                seen[j] = 1
                                pts.append((nx, ny))
                                stack.append((nx, ny))
            if len(pts) >= min_area:
                out.append(Region(c, pts))
    out.sort(key=lambda r: -r.area)
    return out


class Px(object):
    """只在「仍是原底色」的像素上落笔的安全画笔（装饰像素一律不覆盖）。"""

    def __init__(self, im):
        self.im = im
        self.px = im.load()
        self.w, self.h = im.size
        self.n = 0

    def put(self, x, y, base, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            p = self.px[x, y]
            if p[3] >= ALPHA_SOLID and p[:3] == base:
                self.px[x, y] = (c[0], c[1], c[2], 255)
                self.n += 1
                return True
        return False

    def hseg(self, x0, x1, y, base, c):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.put(x, y, base, c)

    def vseg(self, x, y0, y1, base, c):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.put(x, y, base, c)


def _spread(rng, lo, hi, n, gap=4):
    """在 [lo,hi] 里撒 n 个互不相同、间距 >= gap 的位置（不等距）。"""
    if hi < lo:
        return []
    for _try in range(40):
        pts = [rng.randint(lo, hi) for _ in range(n)]
        if len(set(pts)) < n:
            continue
        ok = True
        for i in range(1, len(pts)):
            if abs(pts[i] - pts[i - 1]) < gap:
                ok = False
                break
        if ok:
            return pts
    return sorted(set(rng.randint(lo, hi) for _ in range(n)))


# ------------------------------------------------------------------ 1) 轮廓 1px 化
def refine_alpha(im):
    """2px 块状台阶削成 1px 阶梯，只改 alpha。

    判据（针对「实心区凸角」）：左/上透明、右/下不透明、且**对角不透明**。
    对角条件是为了保护空心画框与 1px 细线的转角（那些位置对角是透的），
    否则会把框角啃出缺口。幂等：削过角的像素自己就变成透明，不会连锁。
    """
    w, h = im.size
    src = im.load()
    solid = [[src[x, y][3] >= ALPHA_SOLID for x in range(w)] for y in range(h)]
    out = im.copy()
    dst = out.load()
    cuts = 0

    def op(x, y):
        return 0 <= x < w and 0 <= y < h and solid[y][x]

    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not solid[y][x]:
                continue
            L, R, U, D = op(x - 1, y), op(x + 1, y), op(x, y - 1), op(x, y + 1)
            if (L, R, U, D) == (False, True, False, True):       # 左上凸角
                cut = op(x + 1, y + 1)
            elif (L, R, U, D) == (True, False, False, True):     # 右上凸角
                cut = op(x - 1, y + 1)
            else:
                continue
            if cut:
                dst[x, y] = (0, 0, 0, 0)
                cuts += 1
    return out, cuts


# ------------------------------------------------------------------ 2) 材质通道
def _is_paper(c):
    """浅色且几乎无彩度 ⇒ 白纸/白布，不是木头（同一件家具里纸面也走木料通道，
    给课程表那张白纸加竖板缝会把它画成脏灰格子）。"""
    return lum(c) >= 150 and (max(c) - min(c)) <= 24


def det_wood(im, rng, cnt, regs):
    """木/漆/板条：板缝 + 短木纹 + 木节 + 受光边。"""
    p = Px(im)
    for r in regs:
        if (r.area < 60 or min(r.pw, r.ph) < 4 or _is_paper(r.c)
                or lum(r.c) <= 60):     # 白纸、深色面都不走木料通道
            # 注：这里**不**加 solidity 门槛。板缝走的是行跨度（span），而
            # 「口」字形框的侧边行拿不到贯穿中空的跨度会被自动跳过，所以框类
            # 家具是安全的；solidity 门槛只留给金属高光（见 det_metal）。
            continue
        dk = tone(cnt, r.c, True)
        lt = tone(cnt, r.c, False, 10, 80)
        n = 1 if min(r.pw, r.ph) < 9 else (2 if min(r.pw, r.ph) < 16 else 3)
        # --- 板缝：沿长边方向，间距 5~9px 不等
        if dk and min(r.pw, r.ph) >= 8:
            if r.horiz:
                for yy in _spread(rng, r.y0 + 2, r.y1 - 2, n, gap=5):
                    sp = r.span(yy)
                    if sp and sp[1] - sp[0] >= 6:
                        p.hseg(sp[0], sp[1], yy, r.c, dk)
            else:
                for xx in _spread(rng, r.x0 + 2, r.x1 - 2, n, gap=5):
                    sp = r.vspan(xx)
                    if sp and sp[1] - sp[0] >= 6:
                        p.vseg(xx, sp[0], sp[1], r.c, dk)
        # --- 短木纹刮痕（2~4px，平行长边）
        if dk and r.area >= 120:
            k = max(2, min(4, r.area // 160))
            for _ in range(k):
                if r.horiz:
                    gy = rng.randint(r.y0 + 1, max(r.y0 + 1, r.y1 - 1))
                    sp = r.span(gy)
                    if sp and sp[1] - sp[0] >= 6:
                        gx = rng.randint(sp[0] + 1, max(sp[0] + 1, sp[1] - 4))
                        p.hseg(gx, min(sp[1], gx + rng.randint(2, 4)), gy, r.c, dk)
                else:
                    gx = rng.randint(r.x0 + 1, max(r.x0 + 1, r.x1 - 1))
                    sp = r.vspan(gx)
                    if sp and sp[1] - sp[0] >= 6:
                        gy = rng.randint(sp[0] + 1, max(sp[0] + 1, sp[1] - 4))
                        p.vseg(gx, gy, min(sp[1], gy + rng.randint(2, 4)), r.c, dk)
        # --- 木节：1px 暗一档（两档会像破洞），每 250px² 一个
        if dk and r.area >= 250:
            for _ in range(1 + (1 if r.area >= 600 else 0)):
                ky = rng.randint(r.y0 + 3, max(r.y0 + 3, r.y1 - 3))
                sp = r.span(ky)
                if sp and sp[1] - sp[0] >= 8:
                    p.put(rng.randint(sp[0] + 3, max(sp[0] + 3, sp[1] - 3)),
                          ky, r.c, dk)
        # --- 受光边：只给横向大面的上沿画 1px 亮线（竖向板不画：
        #     红柱这类竖面被横条切成几段，每段各长一条亮线就成了划痕）
        if lt and r.area >= 200 and r.horiz:
            sp = r.span(r.y0)
            if sp and sp[1] - sp[0] >= 8:
                p.hseg(sp[0] + 1, sp[1] - 1, r.y0, r.c, lt)
    return p.n


def det_metal(im, rng, cnt, regs):
    """金属：左沿高光 + 右沿冷暗面 + 1~2 道接缝 + 铆钉。"""
    p = Px(im)
    for r in regs:
        # solidity 门槛只给金属：自行车的斜管是细长斜块，沿 vspan 画 1px 高光线
        # 会连成 45° 同色斜串（_pxaudit b2 判据），必须跳过。
        if r.area < 50 or min(r.pw, r.ph) < 4 or r.solid < 0.55:
            continue
        hi = tone(cnt, r.c, False, 10, 90)
        dk = tone(cnt, r.c, True, 8, 80)
        if hi:
            for y in range(r.y0 + 1, r.y1):
                sp = r.span(y)
                if sp:
                    p.put(sp[0] + 1, y, r.c, hi)
        if dk:
            for y in range(r.y0 + 1, r.y1):
                sp = r.span(y)
                if sp:
                    p.put(sp[1] - 1, y, r.c, dk)
        if dk and r.ph >= 8:
            for yy in _spread(rng, r.y0 + 2, r.y1 - 2,
                              1 if r.ph < 14 else 2, gap=5):
                sp = r.span(yy)
                if sp and sp[1] - sp[0] >= 8:
                    p.hseg(sp[0] + 1, sp[1] - 1, yy, r.c, dk)
        if hi and r.area >= 200:            # 铆钉
            for ry in (r.y0 + 2, r.y1 - 2):
                sp = r.span(ry)
                if sp and sp[1] - sp[0] >= 6:
                    p.put(sp[0] + 2, ry, r.c, hi)
    return p.n


def det_cloth(im, rng, cnt, regs):
    """布/纸：上沿内收阴影 + 1~2 条折痕。"""
    p = Px(im)
    for r in regs:
        if r.area < 80 or r.pw < 8 or r.ph < 5:
            continue
        dk = tone(cnt, r.c, True, 6, 60)
        lt = tone(cnt, r.c, False, 6, 60)
        if dk:
            sp = r.span(r.y0 + 1)
            if sp and sp[1] - sp[0] >= 6:
                p.hseg(sp[0] + 1, sp[1] - 1, r.y0 + 1, r.c, dk)
        if r.ph >= 10:
            for yy in _spread(rng, r.y0 + 3, r.y1 - 2, 1 if r.ph < 20 else 2, gap=6):
                sp = r.span(yy)
                if not sp or sp[1] - sp[0] < 10:
                    continue
                if lt:
                    p.hseg(sp[0] + 1, max(sp[0] + 2, sp[1] - rng.randint(2, 5)),
                           yy, r.c, lt)
                if dk:
                    p.hseg(sp[0] + rng.randint(2, 5), sp[1] - 1, yy + 1, r.c, dk)
    return p.n


def det_stone(im, rng, cnt, regs):
    """石/灰泥：稀疏 1px 麻点。"""
    p = Px(im)
    for r in regs:
        if r.area < 80 or r.pw < 4 or r.ph < 4:
            continue
        dk = tone(cnt, r.c, True, 8, 70)
        if not dk:
            continue
        n = max(2, min(5, r.area // 300))
        for _ in range(n):
            yy = rng.randint(r.y0 + 1, r.y1 - 1)
            sp = r.span(yy)
            if sp and sp[1] - sp[0] >= 4:
                p.put(rng.randint(sp[0] + 1, sp[1] - 1), yy, r.c, dk)
    return p.n


def det_dark(im, rng, cnt, regs):
    """深色面板（黑板）：长短不一的 1px 淡擦痕。"""
    p = Px(im)
    for r in regs:
        if r.area < 400 or r.pw < 24 or r.ph < 8:
            continue
        lt = tone(cnt, r.c, False, 6, 70)
        if not lt:
            continue
        for _ in range(2 + (1 if r.ph >= 24 else 0)):
            yy = rng.randint(r.y0 + 3, r.y1 - 3)
            sp = r.span(yy)
            if not sp or sp[1] - sp[0] < 12:
                continue
            sx = rng.randint(sp[0] + 2, max(sp[0] + 2, sp[1] - 12))
            p.hseg(sx, min(sp[1] - 1, sx + rng.randint(4, 12)), yy, r.c, lt)
    return p.n


def det_cinder(im, rng, cnt, regs):
    """煤渣跑道：接缝消除 + 稀疏煤渣 + 水平分道线（固定行 ⇒ 左右平铺连成一条线）。

    用法实测（`_ref/houses/houses_data.json` 里 56 条「跑道」全是 1x1、同一 y、
    x 连续的横排）⇒ 分道线必须水平，画成竖线只会得到一根根孤立的白柱。

    `seamless`：这批跑道是 56 块 1x1 拼一个体育场形，每块自带 1px 深色描边的话
    拼起来就是一堵「红砖墙」（实机截图确认过）。跑道是一整条面，所以把描边那一圈
    还原成底色，只留白虚线当分道线 —— 描边色从块的左沿采样，不做猜测。
    """
    p = Px(im)
    if not regs:
        return 0
    r = regs[0]                     # 砖红底 = 面积最大的面
    px = im.load()
    y_mid = (r.y0 + r.y1) // 2
    edge = None                     # 该行最左边的那个不透明像素 = 描边色
    for xx in range(im.width):
        q = px[xx, y_mid]
        if q[3] >= ALPHA_SOLID:
            edge = q[:3]
            break
    if edge is not None and edge != r.c:
        for yy in range(im.height):
            for xx in range(im.width):
                q = px[xx, yy]
                if q[3] >= ALPHA_SOLID and q[:3] == edge:
                    px[xx, yy] = (r.c[0], r.c[1], r.c[2], 255)
                    p.n += 1
    # 左右补齐：这批发电件左右各留 2px 透明（K=2 的半格留白），56 块横排时
    # 就是一条条断开的红砖、缝里透出草地（实机 6× 截图可见）。跑道是一整条面，
    # 所以把左右留白填成底色；纵向留 2px 不动（那是贴地阴影）。
    for yy in range(r.y0, r.y1 + 1):
        for xx in list(range(0, r.x0)) + list(range(r.x1 + 1, im.width)):
            q = px[xx, yy]
            if q[3] == 0:
                px[xx, yy] = (r.c[0], r.c[1], r.c[2], 255)
                p.n += 1
    dk = tone2(cnt, r.c, True, 24, 150)
    lt = tone(cnt, r.c, False, 30, 160)
    if lt:                          # 分道线：固定行、贯穿砖红面全宽
        yy = r.y0 + 9
        sp = r.span(yy)
        if sp and sp[1] - sp[0] >= 8:
            p.hseg(sp[0] + 1, sp[1] - 1, yy, r.c, lt)
    if not dk:
        return p.n
    # 煤渣颗粒：短横划（2~4px）+ 散点，不等距、都不贴轮廓边。
    # 密度按实机 6× 观感定：太稀读起来还是「一块红」（用户原话），
    # 9 条短划 + 7 个暗点 + 4 个亮点，1x1 块里才有「煤渣面」的颗粒感。
    for _ in range(9):
        yy = rng.randint(r.y0 + 2, r.y1 - 2)
        sp = r.span(yy)
        if not sp or sp[1] - sp[0] < 10:
            continue
        sx = rng.randint(sp[0] + 2, sp[1] - 6)
        p.hseg(sx, sx + rng.randint(2, 4), yy, r.c, dk)
    for _ in range(7):
        yy = rng.randint(r.y0 + 2, r.y1 - 2)
        sp = r.span(yy)
        if not sp or sp[1] - sp[0] < 8:
            continue
        p.put(rng.randint(sp[0] + 2, sp[1] - 2), yy, r.c, dk)
    if lt:                          # 少量亮点 = 反光的碎石子
        for _ in range(4):
            yy = rng.randint(r.y0 + 2, r.y1 - 2)
            if yy == r.y0 + 9:      # 别压在分道线上
                continue
            sp = r.span(yy)
            if not sp or sp[1] - sp[0] < 8:
                continue
            p.put(rng.randint(sp[0] + 2, sp[1] - 2), yy, r.c, lt)
    return p.n


# ------------------------------------------------------------------ 3) 色板守卫
def palette_guard(im, max_cols=12):
    """低于审计阈值的颜色吸附到最近的高频色，并保证色数 <= max_cols。

    审计口径（`lab/_pxaudit.py`）：覆盖 >= max(6, round(opaque*0.005)) 的颜色才算
    「主色板」，其余算反锯齿。这里提前做同样的合并 ⇒ aa_px 恒为 0。
    """
    w, h = im.size
    px = im.load()
    cnt = hist(px, w, h)
    op = sum(cnt.values())
    if not op:
        return 0
    thr = max(6, int(round(op * 0.005)))
    keep = [c for c, n in cnt.items() if n >= thr]
    if len(keep) > max_cols:            # 只保留用得最多的前 max_cols 种
        keep = sorted(keep, key=lambda c: -cnt[c])[:max_cols]
    if not keep:
        return 0
    merged = 0
    for c in list(cnt):
        if c in keep or cnt[c] >= thr:
            continue
        tgt = min(keep, key=lambda k: sum((k[i] - c[i]) ** 2 for i in range(3)))
        for y in range(h):
            for x in range(w):
                q = px[x, y]
                if q[3] >= ALPHA_SOLID and q[:3] == c:
                    px[x, y] = (tgt[0], tgt[1], tgt[2], 255)
                    merged += 1
    return merged


# ------------------------------------------------------------------ 总入口
KINDS = {
    "wood": ("wood", "lac", "crate", "bag", "yellow", "sand"),
    "metal": ("metal", "grey"),
    "cloth": ("cloth", "paper", "white", "green", "blue", "red"),
    "stone": ("stone",),
    "dark": ("dark",),
}


def kind_of(palkey, slug, tpl):
    """色板键 + 模板名 → 材质通道名。跑道(decal)单独走煤渣通道。"""
    if slug.startswith("paodao") or tpl == "decal":
        return "cinder"
    for k, keys in KINDS.items():
        if palkey in keys:
            return k
    return "wood"


def apply(im, kind, seed, verbose=False):
    """对一张已画好的图施加 1px 细节通道。返回 (im, stats)。"""
    import random
    rng = random.Random(seed)
    st = {"refine": 0, "detail": 0, "merged": 0, "kind": kind, "regs": 0}
    im, st["refine"] = refine_alpha(im)
    px = im.load()
    cnt = hist(px, im.width, im.height)
    regs = regions(px, im.width, im.height)
    st["regs"] = len(regs)
    fn = {"wood": det_wood, "metal": det_metal, "cloth": det_cloth,
          "stone": det_stone, "dark": det_dark, "cinder": det_cinder}.get(kind,
                                                                        det_wood)
    st["detail"] = fn(im, rng, cnt, regs)
    # 木件里的深色面（黑板面、深漆面）不画板缝、改画粉笔擦痕：
    # 木板缝长在黑板上就是一道道横线，黑板真正该有的是擦不干净的粉笔灰。
    if kind == "wood":
        dark = [r for r in regs
                if lum(r.c) <= 60 and r.area >= 400
                and r.area >= 0.55 * r.pw * r.ph]       # 只认实心大面，不碰描边环
        if dark:
            st["detail"] += det_dark(im, rng, cnt, dark)
    st["merged"] = palette_guard(im)
    if verbose:
        print("  DETAIL %-6s refine=%3d detail=%4d merged=%3d regs=%d"
              % (kind, st["refine"], st["detail"], st["merged"], st["regs"]))
    return im, st


# ------------------------------------------------------------------ 单独调试
def _probe(name):
    import os
    import sys
    from PIL import Image
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    fp = os.path.join(root, "assets", "village", "props2", name)
    im = Image.open(fp).convert("RGBA")
    px = im.load()
    cnt = hist(px, im.width, im.height)
    op = sum(cnt.values())
    print("PROBE %s %dx%d opaque=%d thr=%d colors=%d"
          % (name, im.width, im.height, op, max(6, int(round(op * 0.005))),
             len(cnt)))
    for c, _n in ramp(cnt):
        dk1 = tone(cnt, c, True)
        dk2 = tone2(cnt, c, True)
        lt = tone(cnt, c, False, 10, 80)
        print("   #%02X%02X%02X %5d lum=%5.1f dark1=%-8s dark2=%-8s light=%-8s"
              % (c[0], c[1], c[2], _n, lum(c),
                 "-" if dk1 is None else "#%02X%02X%02X" % dk1[:3],
                 "-" if dk2 is None else "#%02X%02X%02X" % dk2[:3],
                 "-" if lt is None else "#%02X%02X%02X" % lt[:3]))
    for r in regions(px, im.width, im.height)[:10]:
        print("   REG area=%-5d bbox=x%d..%d y%d..%d %dx%d %s #%02X%02X%02X"
              % (r.area, r.x0, r.x1, r.y0, r.y1, r.pw, r.ph,
                 "H" if r.horiz else "V", r.c[0], r.c[1], r.c[2]))


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "probe":
        _probe(sys.argv[2])
    else:
        print(__doc__)
        print("usage: python lab/_furn2_detail.py probe <props2 下的文件名>")