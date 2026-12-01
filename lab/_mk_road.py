"""路面瓦片：五帧各一张 96×96 无缝可平铺（PIL/numpy 程序生成，不用图像模型）。

用户 m00001：「道路太简陋了，单纯是色块」。旧图 road_tiles_l8.png / road_a5_tiles_l8.png
都是 32×32、1024 像素里 999 个同色（只剩 2 处小斑点）—— 平铺出来就是一块纯色地板，
而且 A1–A4 共用同一张 ⇒ 1926 年的土路和 2001 年的柏油路长得一模一样。

本脚本按年代各出一张（都是「路面」一种形态，不做交叉口/边沿瓦）：
  a1_1926 土路      车辙两道 + 碎石 + 干草根（1926 年的村里没有沥青）
  a2_1951 夯土碎石  踩实的平滑斑 + 密碎石 + 零星砖渣
  a3_1976 水泥砂石  32px 板块接缝 + 板面踩亮 + 砂眼/细裂纹
  a4_2001 旧柏油    龟裂细纹网 + 一块修补补丁（沥青色差）
  a5_2026 新柏油    颗粒均匀 + 少量油渍，最干净

三条铁律（与 lab/_mk_floor.py / _ground_super.py 同一口径）：
  1. 96×96 = 32 的整数倍（`draw_texture_rect(..., tile=true)` 按纹理尺寸重复，
     96 把花纹周期从 32 拉到 96；测试口径也要求 32 的整数倍且 ≤128）；
  2. **四边逐像素相同**（末列 = 首列、末行 = 首行）⇒ 平铺后没有接缝；
  3. 颜色全部来自每帧的固定色板（≤12 色，低饱和土色/冷灰），不做渐变、不做重采样。

## 画法：只用 1..8px 的不规则团块 + 1px 颗粒
第一版用过「正弦场量化」铺大块色调（抄 lab/_mk_rock32.py），4× 一看是**迷彩圆斑**：
正弦的等值线是圆的，量化后就是一排排同心圆，比色块还假。改成随机连通团块
（`clumps` / `blot`）：形状不规则、大小 1..8px，和地表的「踩踏/砂砾」同构。
颗粒也压低了对比（±6..12 个色阶，不用纯白/纯黑），否则 1:1 平铺是"盐椒噪声"。

## 为什么 A1–A3 的低频必须 32 周期（实测引擎口径，别踩）
`world_view.gd` 的路是**逐 rect** 调 `draw_texture_rect(tex, rect, true)`：
平铺相位从**每个 rect 的原点**起算，不是世界坐标。而 A1–A3 的路是成百上千个
**32 宽 × 64 高**的小 rect 串起来的 ⇒ 每 32px 相位归零一次、每 64px 纵向归零一次。
所以跨 32 边界的**大块**低频内容会被硬切（接缝变成竖直硬边）。对策：
车速辙/板块接缝/踩痕这些"横贯整条路"的东西做 **32 周期**（相位切了也接得上）；
碎石、颗粒、草根这些 1..4px 的小东西按 96 周期随机撒 —— 高频被切断本来就看不见。
A4/A5 的主路是一条 1744×128 的大 rect，相位不重启，低频才可以真按 96 走。
（根治要改 world_view.gd 的绘制方式，本轮白名单不允许，记在 docs/FEEDBACK-road-art.md。）
"""

import os
import sys

import numpy as np
from PIL import Image

S = 96
DIR = os.path.join("assets", "village", "scene")
SHOT = os.path.join("lab", "_shots")


# ---------------------------------------------------------------- 栅格工具
def canvas(base):
    img = np.zeros((S, S, 3), dtype=np.uint8)
    img[:] = base
    return img


def put(img, x, y, c):
    """单像素，坐标对 96 取模 ⇒ 跨接缝的特征自动绕回，不会被切断。"""
    img[int(y) % S, int(x) % S] = c


def put32(img, x, y, c):
    """单像素，按 32 周期铺满 3×3 块（车辙/接缝这类必须横贯整条路的低频内容用）。

    A1–A3 的路是 32 宽的小 rect，平铺相位每 32px 归零 ⇒ 低频线必须每 32px 重复一次，
    rect 接缝处才接得上（不然每一块边缘都是一道硬切）。
    """
    yy = int(y) % 32
    xx = int(x) % 32
    for oy in (0, 32, 64):
        for ox in (0, 32, 64):
            img[yy + oy, xx + ox] = c


def clumps(img, rng, color, count, lo=1, hi=4):
    """n 团不规则连通碎块（每团 lo..hi 个像素，随机四连通生长）。"""
    for _ in range(int(count)):
        x = int(rng.integers(0, S))
        y = int(rng.integers(0, S))
        for _ in range(int(rng.integers(lo, hi + 1))):
            put(img, x, y, color)
            if rng.random() < 0.5:
                x += int(rng.integers(-1, 2))
            else:
                y += int(rng.integers(-1, 2))


def blot(img, rng, color, cx, cy, count, spread=5, lo=2, hi=5):
    """围绕一点的松散团块（踩实的斑、油渍）—— 不用圆盘，避免同心圆。"""
    for _ in range(int(count)):
        x = int(cx + rng.normal(0, spread * 0.55))
        y = int(cy + rng.normal(0, spread * 0.55))
        for _ in range(int(rng.integers(lo, hi + 1))):
            put(img, x, y, color)
            if rng.random() < 0.5:
                x += int(rng.integers(-1, 2))
            else:
                y += int(rng.integers(-1, 2))


def walk(img, x, y, steps, c, rng):
    """随机游走 1px 细线（裂纹/草根）；96 取模绕回。"""
    for _ in range(int(steps)):
        put(img, x, y, c)
        if rng.random() < 0.55:
            x += int(rng.integers(-1, 2))
        else:
            y += int(rng.integers(-1, 2))


def walk_dir(img, x, y, steps, c, rng, dx=1, dy=0):
    """带主方向的 1px 线（裂纹）：主方向走 60%，其余横摆 1px —— 不然只是乱涂的墨点。"""
    for _ in range(int(steps)):
        put(img, x, y, c)
        r = rng.random()
        if r < 0.60:
            x += dx
            y += dy
        elif r < 0.85:
            y += int(rng.integers(-1, 2))
            x += dx if rng.random() < 0.5 else 0
        else:
            x += int(rng.integers(-1, 2))


def speckle(img, rng, color, prob):
    """1px 颗粒（不向下长，避免"雨丝"）。"""
    img[rng.random((S, S)) < prob] = color


def stone(img, x, y, w, h, top, dark, rng):
    """小石子：不规则 1..3px 亮块，约四成带一个暗像素当影子（别做白高光条）。"""
    for yy in range(h):
        for xx in range(w):
            if w > 1 and h > 1 and rng.random() < 0.18:
                continue          # 缺角 = 不规则
            put(img, x + xx, y + yy, top)
    if rng.random() < 0.40:
        put(img, x + int(rng.integers(0, w)), y + h, dark)


def weld(img):
    """末列 = 首列、末行 = 首行 ⇒ 四边逐像素相同（与 ground/floor 同一口径）。"""
    img[:, -1] = img[:, 0]
    img[-1, :] = img[0, :]


def ncol(img):
    return len(np.unique(img.reshape(-1, 3), axis=0))


# ---------------------------------------------------------------- 色板
# 全部低饱和；土色系沿用路面现状 (126,100,64)，柏油沿用 (72,71,66)。
A1 = dict(  # 1926 土路
    d0=(126, 100, 64),   # 基色 黄土
    d1=(136, 110, 73),   # 亮一档（干土）
    d2=(146, 121, 84),   # 浮土
    d3=(114, 90, 57),    # 暗一档（被踩实）
    d4=(101, 79, 50),    # 车辙底
    d5=(90, 70, 44),     # 深辙/石缝
    st=(146, 125, 92),   # 碎石亮面
    sd=(92, 72, 46),     # 碎石暗边
    gr=(108, 102, 62),   # 干草根（低饱和橄榄）
)
A2 = dict(  # 1951 夯土 + 碎石
    d0=(133, 111, 78),
    d1=(142, 120, 87),
    d2=(151, 131, 97),
    d3=(121, 100, 69),
    d4=(108, 88, 60),
    d5=(96, 78, 53),
    st=(155, 138, 105),  # 碎石（比 A1 多、更白）
    sd=(100, 82, 56),
    br=(146, 92, 70),    # 砖渣
    bd=(116, 70, 53),    # 砖渣暗边
)
A3 = dict(  # 1976 水泥 / 砂石
    d0=(148, 144, 134),
    d1=(153, 149, 139),
    d2=(159, 155, 145),
    d3=(140, 136, 126),
    j0=(124, 120, 112),  # 接缝
    j1=(112, 108, 100),  # 接缝最深处
    gr=(166, 162, 150),  # 砂砾亮
    gd=(126, 122, 114),  # 砂砾暗
)
A4 = dict(  # 2001 旧柏油
    d0=(84, 82, 75),
    d1=(90, 88, 81),
    d2=(96, 94, 86),
    d3=(76, 74, 68),
    ag=(100, 98, 90),    # 骨料亮点
    cr=(60, 58, 53),     # 龟裂
    p0=(93, 90, 82),     # 修补补丁（只比旧路面亮一档：96 周期下每 96px 一块，太亮就成了盖章）
    p1=(74, 72, 66),     # 补丁边缘的沥青缝
    ps=(110, 106, 96),   # 补丁里的新骨料
)
A5 = dict(  # 2026 新柏油
    d0=(72, 71, 66),
    d1=(77, 76, 71),
    d2=(83, 82, 76),
    d3=(66, 65, 61),
    ag=(90, 89, 83),     # 骨料（均匀细颗粒）
    dk=(58, 57, 53),
    oil=(64, 62, 58),    # 油渍
    oil2=(60, 58, 55),
)


# ---------------------------------------------------------------- 五种路面
def make_a1(seed=1101):
    """1926 土路：两道车辙（横贯整条路）+ 碎石 + 干草根。"""
    p = A1
    img = canvas(p["d0"])
    rng = np.random.default_rng(seed)

    # 土色斑驳：不规则团块（不是圆斑），压成低对比的"踩花"地
    clumps(img, rng, p["d3"], 150, 2, 5)
    clumps(img, rng, p["d1"], 110, 2, 4)
    clumps(img, rng, p["d2"], 34, 1, 3)
    clumps(img, rng, p["d5"], 18, 1, 2)

    # 车辙两道：上沿是被轮子挤起来的浮土棱（亮），辙底两行深，最深处再压一格。
    # 辙宽沿路走会晃（牛车/独轮车不在一条线上），宽度按 32 周期的伪随机序列抖 1px。
    # 32 周期 ⇒ 96 高里有 3 道；A1–A3 的路只有 64 高，正好看到 2 道。
    for base_y in (20, 52, 84):
        rng2 = np.random.default_rng(seed + base_y)
        wob = [(int(rng2.integers(0, 2)) if (x // 7) % 2 else 0) for x in range(S)]
        for x in range(S):
            w = wob[x]
            put32(img, x, base_y - 3 - w, p["d2"])   # 浮土棱（被挤到辙边）
            put32(img, x, base_y - 2 - w, p["d1"])
            put32(img, x, base_y - 1 - w, p["d3"])
            put32(img, x, base_y, p["d4"])
            put32(img, x, base_y + 1, p["d4"])
            put32(img, x, base_y + 2, p["d3"])
            put32(img, x, base_y + 3, p["d1"])
        # 辙底不是一条死线：随机断成 3..9px 的短段，偶尔抬亮一格（压不到的地方）
        x = 0
        while x < S:
            seg = int(rng2.integers(3, 10))
            if rng2.random() < 0.45:
                for xx in range(x, min(S, x + seg)):
                    put32(img, xx, base_y + 1, p["d5"])   # 最深的一道
            if rng2.random() < 0.30:
                for xx in range(x, min(S, x + seg)):
                    put32(img, xx, base_y, p["d3"])
            x += seg + int(rng2.integers(0, 5))

    # 碎石：2..3px，不规则的
    for _ in range(26):
        stone(img, int(rng.integers(0, S)), int(rng.integers(0, S)),
              int(rng.integers(1, 4)), int(rng.integers(1, 3)),
              p["st"], p["sd"], rng)

    # 颗粒（低对比，别撒成盐椒）
    speckle(img, rng, p["d3"], 0.030)
    speckle(img, rng, p["d1"], 0.024)
    speckle(img, rng, p["d2"], 0.010)
    speckle(img, rng, p["d5"], 0.006)

    # 干草根：辙边与路中间都有，几根 2..3px 的短须（草被车碾断了只剩根）
    for _ in range(12):
        walk(img, int(rng.integers(0, S)), int(rng.integers(0, S)),
             int(rng.integers(2, 4)), p["gr"], rng)
    for _ in range(8):
        put(img, int(rng.integers(0, S)), int(rng.integers(13, 27)), p["gr"])
    return img


def make_a2(seed=2202):
    """1951 夯土 + 碎石：比 A1 亮、比 A1 平（被踩实了），密碎石 + 零星砖渣。"""
    p = A2
    img = canvas(p["d0"])
    rng = np.random.default_rng(seed)

    clumps(img, rng, p["d3"], 120, 2, 5)
    clumps(img, rng, p["d1"], 100, 2, 4)
    clumps(img, rng, p["d2"], 30, 1, 3)

    # 「被踩实」的平滑斑：每块 32 格里一团松散的深色 + 一道亮抹痕（32 周期才接得上）
    for oy in (0, 32, 64):
        for ox in (0, 32, 64):
            for _ in range(9):
                blot(img, rng, p["d3"], ox + 19, oy + 13, 5, 4)
            for _ in range(4):
                blot(img, rng, p["d1"], ox + 11, oy + 24, 3, 3)

    # 车辙：比 A1 浅、比 A1 断续（土地已夯得比较硬）
    for base_y in (21, 53, 85):
        for x in range(S):
            put32(img, x, base_y, p["d4"])
            put32(img, x, base_y + 1, p["d3"])
        rng2 = np.random.default_rng(seed + base_y)
        x = 0
        while x < S:
            seg = int(rng2.integers(4, 12))
            if rng2.random() < 0.45:
                for xx in range(x, min(S, x + seg)):
                    put32(img, xx, base_y, p["d3"])
            x += seg + int(rng2.integers(1, 6))

    # 碎石更密更小（夯土里掺的碎石子）
    for _ in range(42):
        stone(img, int(rng.integers(0, S)), int(rng.integers(0, S)),
              int(rng.integers(1, 3)), int(rng.integers(1, 3)),
              p["st"], p["sd"], rng)

    # 砖渣：3 块 3×2 ~ 4×2，带暗边（村里拆过墙、拿碎砖垫过路）
    for _ in range(3):
        bx = int(rng.integers(0, S))
        by = int(rng.integers(0, S))
        w = int(rng.integers(3, 5))
        for xx in range(w):
            put(img, bx + xx, by, p["br"])
            put(img, bx + xx, by + 1, p["br"])
            put(img, bx + xx, by + 2, p["bd"])
        put(img, bx + w, by, p["bd"])
        put(img, bx + w, by + 1, p["bd"])

    speckle(img, rng, p["d3"], 0.030)
    speckle(img, rng, p["d2"], 0.018)
    speckle(img, rng, p["d5"], 0.010)
    return img


def make_a3(seed=3303):
    """1976 水泥/砂石：32px 板块 + 接缝线 + 板面踩亮 + 砂眼细裂纹。"""
    p = A3
    img = canvas(p["d0"])
    rng = np.random.default_rng(seed)

    # 板面本身很平（水泥就该平）：只留 ±1 档的浇筑色差，用松散团块，不用圆
    clumps(img, rng, p["d1"], 90, 3, 7)
    clumps(img, rng, p["d3"], 40, 2, 4)

    # 每 32px 一块板：板心被踩亮、靠近接缝的一圈压暗。中心与形状逐块随机
    # （v2 用固定中心 ⇒ 九块板的踩痕一模一样，1:1 平铺能看出"盖章"重复）。
    for oy in (0, 32, 64):
        for ox in (0, 32, 64):
            cx = ox + 10 + int(rng.integers(0, 13))
            cy = oy + 10 + int(rng.integers(0, 13))
            for _ in range(int(rng.integers(4, 8))):
                blot(img, rng, p["d2"], cx, cy, 4, 5)
            for _ in range(int(rng.integers(2, 5))):
                blot(img, rng, p["d3"], ox + 2, oy + int(rng.integers(2, 30)), 3, 3)
            for _ in range(int(rng.integers(2, 5))):
                blot(img, rng, p["d3"], ox + int(rng.integers(2, 30)), oy + 29, 3, 3)
            # 板与板之间还有 ±1 档的浇筑色差（模板拼缝漏浆），整块轻微提/压
            tone = p["d1"] if rng.random() < 0.45 else None
            if tone:
                for _ in range(6):
                    blot(img, rng, tone, ox + int(rng.integers(4, 28)),
                         oy + int(rng.integers(4, 28)), 6, 7)

    # 接缝：横竖各一条 2px（1px 过渡 + 1px 最深）。缝按 32 网格走，
    # A1–A3 的路是 32×64 的小 rect，左边缘/上边缘正好落在缝上 ⇒ 缝是连续的。
    for oy in (0, 32, 64):
        for x in range(S):
            put(img, x, oy, p["j0"])
            put(img, x, oy + 1, p["j1"])
    for ox in (0, 32, 64):
        for y in range(S):
            put(img, ox, y, p["j0"])
            put(img, ox + 1, y, p["j1"])

    # 砂眼 + 细骨料
    speckle(img, rng, p["gd"], 0.026)
    speckle(img, rng, p["gr"], 0.018)
    clumps(img, rng, p["gr"], 14, 1, 2)
    clumps(img, rng, p["gd"], 10, 1, 2)

    # 细裂纹：从接缝往板心走 5..9px 的发丝裂（32 周期，不在 rect 边缘被切一半）
    for k in range(6):
        ox = (k % 3) * 32
        oy = (k // 3) * 32
        x = ox + 1 + int(rng.integers(0, 7))
        y = oy + 3
        for _ in range(int(rng.integers(5, 10))):
            put(img, x, y, p["gd"])
            x += int(rng.integers(0, 2))
            y += int(rng.integers(0, 2))
    return img


def make_a4(seed=4404):
    """2001 旧柏油：龟裂细纹网 + 一块修补补丁（沥青色差）。"""
    p = A4
    img = canvas(p["d0"])
    rng = np.random.default_rng(seed)

    # 旧路面有轻微起伏色差（96 周期，A4 主路是 1744×128 的大 rect，相位不重启）
    clumps(img, rng, p["d3"], 130, 3, 8)
    clumps(img, rng, p["d1"], 100, 3, 7)
    clumps(img, rng, p["d2"], 30, 2, 4)

    # 沥青骨料：老化后骨料露出来，颗粒比新路乱
    speckle(img, rng, p["ag"], 0.028)
    speckle(img, rng, p["d3"], 0.035)
    speckle(img, rng, p["d2"], 0.012)
    clumps(img, rng, p["ag"], 25, 1, 2)

    # 龟裂：沿路走向的主裂（水平方向为主）+ 几条横向连通裂，再挂分支。
    # 主方向走法见 walk_dir —— 纯随机游走只会画出一堆墨点，读不出"裂"。
    for sx, sy, n in ((2, 22, 66), (0, 58, 70), (24, 96, 62), (60, 40, 54)):
        walk_dir(img, sx, sy, n, p["cr"], rng, 1, 0)
    for sx, sy, n in ((40, 96, 34), (78, 30, 28), (16, 4, 30)):
        walk_dir(img, sx, sy, n, p["cr"], rng, 0, 1)
    for _ in range(7):
        walk(img, int(rng.integers(0, S)), int(rng.integers(0, S)),
             int(rng.integers(5, 12)), p["cr"], rng)

    # 修补补丁：22×15，边缘是"沥青补上去再压平"的不规则齿边（不是印章一样的矩形），
    # 色调只比旧路面亮一档 + 三条边一道暗缝。96 周期下每 96px 会出现一块，
    # 用齿边和低对比压住"盖章"感（本轮不改世界坐标相位，记在 FEEDBACK 里）。
    px, py, pw, ph = 52, 54, 22, 15
    for y in range(py + 2, py + ph - 2):
        for x in range(px, px + pw):
            e = min(x - px, px + pw - 1 - x, y - py, py + ph - 1 - y)
            if 0 < e < 2 and rng.random() < 0.4:
                continue                      # 齿边：外两圈随机缺
            put(img, x, y, p["p0"])
    # 补丁里的新骨料（比周围密、颗粒更圆）
    for _ in range(26):
        put(img, px + 2 + int(rng.integers(0, pw - 4)),
            py + 2 + int(rng.integers(0, ph - 4)), p["ps"])
    # 补缝：下沿和右沿一道暗缝（补上去的那块压在新沥青上，缝在低处）
    for x in range(px + 2, px + pw - 3):
        put(img, x, py + ph - 1, p["p1"])
        if rng.random() < 0.5:
            put(img, x, py + ph, p["p1"])
    for y in range(py + 2, py + ph - 3):
        put(img, px + pw - 1, y, p["p1"])
        if rng.random() < 0.5:
            put(img, px + pw, y, p["p1"])
    # 补丁边上的沥青封边（修补时抹出去的一道黑油），把矩形轮廓磨掉一点
    for _ in range(3):
        walk(img, px + int(rng.integers(0, pw)), py + ph + 1,
             int(rng.integers(6, 16)), p["cr"], rng)
    return img


def make_a5(seed=5505):
    """2026 新柏油：颗粒均匀 + 少量油渍；不龟裂、不清补丁（边缘最齐）。"""
    p = A5
    img = canvas(p["d0"])
    rng = np.random.default_rng(seed)

    # 新路面几乎平：只有极低的明暗起伏（±5 色阶），避免整块死平
    clumps(img, rng, p["d1"], 110, 4, 9)
    clumps(img, rng, p["d3"], 60, 3, 6)

    # 颗粒"均匀"是这张的要害：密度一致、颗粒一致、不结团。
    # 密度略提（1:1 屏上要能看出砂粒感，不能又退回"一块深灰"）。
    speckle(img, rng, p["ag"], 0.034)
    speckle(img, rng, p["dk"], 0.034)
    speckle(img, rng, p["d2"], 0.014)
    for _ in range(34):
        x = int(rng.integers(0, S))
        y = int(rng.integers(0, S))
        put(img, x, y, p["ag"])
        put(img, x + 1, y, p["ag"])

    # 油渍：两团很淡的暗斑（新路只有车位/路口附近有油渍），也是松散团块不是圆盘
    for _ in range(16):
        blot(img, rng, p["oil"], 26, 24, 4, 6)
    for _ in range(10):
        blot(img, rng, p["oil2"], 27, 25, 3, 3)
    for _ in range(12):
        blot(img, rng, p["oil"], 66, 70, 4, 5)
    return img


# ---------------------------------------------------------------- 主流程
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    specs = [
        ("road_a1_tiles.png", make_a1(), "1926 土路 车辙+碎石+草根"),
        ("road_a2_tiles.png", make_a2(), "1951 夯土碎石 踩实+砖渣"),
        ("road_a3_tiles.png", make_a3(), "1976 水泥砂石 板块接缝"),
        ("road_a4_tiles.png", make_a4(), "2001 旧柏油 龟裂+补丁"),
        ("road_a5_tiles.png", make_a5(), "2026 新柏油 均匀颗粒+油渍"),
    ]
    made = []
    bad = 0
    for name, img, note in specs:
        weld(img)
        c = ncol(img)
        dl = int(np.abs(img[:, 0].astype(int) - img[:, -1].astype(int)).max())
        dt = int(np.abs(img[0].astype(int) - img[-1].astype(int)).max())
        # 每个 32×32 格都必须 ≥3 色（测试口径：1 色 = 色块 = 没铺贴图）
        cell_min = min(len(np.unique(img[y:y + 32, x:x + 32].reshape(-1, 3), axis=0))
                       for y in (0, 32, 64) for x in (0, 32, 64))
        flag = "OK"
        if c > 12 or dl != 0 or dt != 0 or cell_min < 3:
            flag = "BAD"
            bad += 1
        Image.fromarray(img, "RGB").save(os.path.join(DIR, name))
        made.append((name, img, note))
        print("%s %-20s %dx%d colours=%2d cellmin=%d edgeLR=%d edgeTB=%d  %s"
              % (flag, name, S, S, c, cell_min, dl, dt, note))
    print("ROAD_MK_DONE bad=%d" % bad)

    # ---- 预览：1:1 平铺（看接缝）+ 4× 放大（看颗粒）----
    os.makedirs(SHOT, exist_ok=True)
    sheet = Image.new("RGB", (S * 3 + 16, (S * 2 + 6) * 5 + 6), (26, 26, 28))
    zoom = Image.new("RGB", (S * 4 + 12, 5 * (S * 4 + 8) + 8), (26, 26, 28))
    for i, (name, img, _n) in enumerate(made):
        t = Image.fromarray(img, "RGB")
        for gy in range(2):
            for gx in range(3):
                sheet.paste(t, (6 + gx * S, 6 + i * (S * 2 + 6) + gy * S))
        z = t.resize((S * 4, S * 4), Image.NEAREST)
        zoom.paste(z, (6, 6 + i * (S * 4 + 8)))
    sheet.save(os.path.join(SHOT, "_road_tiles_1x.png"))
    zoom.save(os.path.join(SHOT, "_road_tiles_4x.png"))
    print("previews: %s/_road_tiles_1x.png %s/_road_tiles_4x.png" % (SHOT, SHOT))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())