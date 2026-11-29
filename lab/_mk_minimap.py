#!/usr/bin/env python3
"""Bake the SHIFT minimap (400x300) and big-map (1200x900) PNGs.

Data sources — BOTH READ-ONLY, this script never writes them:
  * `git show HEAD:data/frames.json`   ← NOT the working copy. The working copy is
    being edited by another agent (door/lot fix); reading it would bake a map that
    does not match the committed world.
  * `_ref/houses/houses_data.json`     ← building footprints (`lot` / `wings`).

World is 4800x3600 (4:3), so:
    400x300  = scale 12  (48 world px per output px)
    1200x900 = scale  4  ( 4 world px per output px)

The big map is **not** an upscale of the small one: the same vector drawing runs
twice with a different `scale`, and line widths are chosen from `scale` (1 px at
12, 2 px at 4). The 1200x900 pass additionally bakes house names and landmark
names at 9 px — text that does not exist at 400x300 at all.

Colour palette (one table, both sizes):
    base      #3a352c   ground                         (spec §2.1)
    water     #38506b   polygon label 河
    road      #6d6350   rect road:true  /  polygon label 路
    field     #5d5b3b   rect label=="" and solid:false（世界视图里就是「田」地块）
    mountain  #4a453c   polygon label 崖 / 山
    house     #241f1a   fill        edge #0f0d0b
    landmark  #c9a45c   2x2 dot (400) / 4x4 dot (1200)

Usage:
    python lab/_mk_minimap.py                 # bake all 10 files + manifest
    python lab/_mk_minimap.py --check         # bake in memory, compare to disk, no writes
"""

import hashlib
import io
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "ui")
HOUSES = os.path.join(ROOT, "_ref", "houses", "houses_data.json")
MANIFEST = os.path.join(ROOT, "lab", "_minimap_bake.json")

WORLD_W, WORLD_H = 4800, 3600

COL_BASE = (0x3A, 0x35, 0x2C)
COL_WATER = (0x38, 0x50, 0x6B)
COL_ROAD = (0x6D, 0x63, 0x50)
COL_FIELD = (0x5D, 0x5B, 0x3B)
COL_MOUNT = (0x4A, 0x45, 0x3C)
COL_HOUSE = (0x24, 0x1F, 0x1A)
COL_EDGE = (0x0F, 0x0D, 0x0B)
COL_LAND = (0xC9, 0xA4, 0x5C)
COL_DAM = (0x4F, 0x44, 0x38)
COL_TUNNEL = (0x0B, 0x0A, 0x08)
COL_ISLAND = (0x6B, 0x7A, 0x4A)
COL_LABEL = (0xCF, 0xC4, 0xA8)

# 地标：按热点标题里的关键字认（标题本身会带年代后缀，不能整串匹配）
LANDMARK_WORDS = ["井", "坝", "槐", "超市", "学校"]

# 房屋名的显示口径：houses_data 的 name 形如
#   "陆家（一字形）· A1 1926 · 受害方"
# 地图上只留第一段（户型），后面两段是给档案/结案表看的。
NAME_SEP = "·"

FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyh.ttc",      # 微软雅黑
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/simhei.ttf",    # 黑体
    "C:/Windows/Fonts/simsun.ttc",    # 宋体
]


# ---------------------------------------------------------------- data --------

def load_frames():
    """HEAD 的 frames.json（工作区版本归 door-fix 那个 agent，这里绝不读）。"""
    raw = subprocess.run(
        ["git", "show", "HEAD:data/frames.json"],
        cwd=ROOT, capture_output=True, check=True,
    ).stdout
    return json.loads(raw.decode("utf-8"))


def load_houses():
    with open(HOUSES, "rb") as f:
        data = json.loads(f.read().decode("utf-8"))
    if isinstance(data, dict):
        data = data.get("houses", data)
    return {h["id"]: h for h in data if isinstance(h, dict) and "id" in h}


def lot_px(house):
    """houses_data 的 lot 是 tile 闭区间；世界矩形 = pos + lot*32（house_shape.gd:462-467）。"""
    x0, y0, x1, y1 = house["lot"]
    return (x0 * 32, y0 * 32, (x1 - x0 + 1) * 32, (y1 - y0 + 1) * 32)


def short_name(house):
    name = str(house.get("name", ""))
    head = name.split(NAME_SEP)[0].strip()
    return head or name


# --------------------------------------------------------------- fonts --------

def pick_font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return None


# ------------------------------------------------------------- drawing --------

class Canvas:
    def __init__(self, scale):
        self.s = scale
        self.w = WORLD_W // scale
        self.h = WORLD_H // scale
        # RGBA 全不透明：这是一张满幅地图，HUD 直接 draw_texture_rect 铺上去，
        # 带 alpha 通道才能让 G1 用「alpha 覆盖率」判定「图不是空的」。
        self.img = Image.new("RGBA", (self.w, self.h), COL_BASE + (255,))
        self.d = ImageDraw.Draw(self.img)
        # 线宽按比例取：12:1 时 1px，4:1 时 2px —— 直接放大 400 的图拿不到这个
        self.lw = 1 if scale >= 8 else 2
        self.big = scale < 8

    def p(self, x, y):
        return (x / self.s, y / self.s)

    def box(self, rect):
        x, y, w, h = rect
        x0, y0 = self.p(x, y)
        x1, y1 = self.p(x + w, y + h)
        # rect 在世界里是 [x, y, w, h]，右下角那一像素要算进来
        return [x0, y0, max(x0, x1 - 1), max(y0, y1 - 1)]

    def poly(self, pts, fill, outline=None):
        ring = [self.p(x, y) for x, y in pts]
        if len(ring) < 3:
            return
        self.d.polygon(ring, fill=fill, outline=outline)


def draw_frame(canvas, frame, houses):
    """一个帧 = 一张图。顺序照 world_view 的分层来（底 → 田 → 水 → 崖 → 路 → 房 → 地标）。"""
    cv = canvas
    shapes = frame.get("shapes", [])

    # 1) 田：world_view.gd:320-330 把「label 为空且非 solid 的 rect」当田地块画
    for s in shapes:
        if s.get("type") == "rect" and s.get("label", "") == "" and not s.get("solid"):
            cv.d.rectangle(cv.box(s["rect"]), fill=COL_FIELD)

    # 2) 河 / 岛 / 崖 / 隧道 这些多边形
    for s in shapes:
        if s.get("type") != "polygon":
            continue
        label = s.get("label", "")
        if label == "河":
            cv.poly(s.get("points", []), COL_WATER)
        elif label == "岛":
            cv.poly(s.get("points", []), COL_ISLAND)
        elif label in ("崖", "山"):
            cv.poly(s.get("points", []), COL_MOUNT)
        elif label == "隧道":
            cv.poly(s.get("points", []), COL_TUNNEL)

    # 3) 路：a1-a3 是 32x64 的小 rect（road:true），a4-a5 是大 rect + 多边形
    for s in shapes:
        if s.get("type") == "rect" and s.get("road"):
            cv.d.rectangle(cv.box(s["rect"]), fill=COL_ROAD)
        elif s.get("type") == "polygon" and s.get("label", "") == "路":
            cv.poly(s.get("points", []), COL_ROAD)

    # 4) 坝 + 路标（路标只有 16x32，12:1 下就是半个像素，跳过以免糊出一片噪点）
    for s in shapes:
        if s.get("type") == "rect" and s.get("label", "") == "坝":
            cv.d.rectangle(cv.box(s["rect"]), fill=COL_DAM)

    # 5) 房屋：按 houses_data 的 lot 画（wings 会重叠加粗，但 lot 外框更准）
    placed = []
    for s in shapes:
        if s.get("type") != "house":
            continue
        hid = s.get("id", "")
        house = houses.get(hid)
        if house is None or "lot" not in house:
            # 数据缺一条也不能整张图塌掉：退回 4x4 tile 的占位方块
            px, py = s.get("pos", [0, 0])
            b = cv.box([px, py, 128, 128])
        else:
            ox, oy = s.get("pos", [0, 0])
            lx, ly, lw, lh = lot_px(house)
            b = cv.box([ox + lx, oy + ly, lw, lh])
        cv.d.rectangle(b, fill=COL_HOUSE, outline=COL_EDGE, width=cv.lw)
        placed.append((hid, house, b))

    # 6) 地标点（井 / 坝 / 老槐 / 超市 / 学校）：坐标取 frames.json 的热点
    font = pick_font(9) if cv.big else None
    marks = []
    for hs in frame.get("hotspots", []):
        title = str(hs.get("title", ""))
        hit = [w for w in LANDMARK_WORDS if w in title]
        if not hit:
            continue
        x, y = hs.get("pos", [0, 0])
        marks.append((title, x, y, hit[0]))

    r = 2 if not cv.big else 4
    for title, x, y, _w in marks:
        cx, cy = cv.p(x, y)
        cv.d.rectangle([cx - r / 2, cy - r / 2, cx + r / 2, cy + r / 2], fill=COL_LAND)
        if font is not None:
            _label(cv.d, font, _word(title), cx + r, cy - 5)

    # 7) 大图才写名字（400x300 上这些字会糊成一片，所以小图不写）
    if font is not None:
        for hid, house, b in placed:
            txt = short_name(house)
            if not txt:
                continue
            tw = cv.d.textlength(txt, font=font)
            tx = (b[0] + b[2]) / 2 - tw / 2
            ty = b[3] + 1
            if tx < 0 or ty + 10 > cv.h:
                continue
            _label(cv.d, font, txt, tx, ty)

    return cv.img


def _word(title):
    for w in LANDMARK_WORDS:
        if w in title:
            return w
    return title


def _label(draw, font, txt, x, y):
    # 先描一层底色再写字：不然压在深色地块上看不清（PIL 没有描边，用 offset 影子）
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        draw.text((x + dx, y + dy), txt, font=font, fill=(0x1A, 0x18, 0x14))
    draw.text((x, y), txt, font=font, fill=COL_LABEL)


# ----------------------------------------------------------------- bake -------

def bake_all():
    """返回 {name: png-bytes}。纯内存，可重复调用（幂等性就靠它验证）。"""
    frames = load_frames()
    houses = load_houses()
    out = {}
    for frame in frames["frames"]:
        fid = frame["id"]
        for scale, prefix in ((12, "minimap"), (4, "mapbig")):
            cv = Canvas(scale)
            img = draw_frame(cv, frame, houses)
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            out["%s_%s.png" % (prefix, fid)] = buf.getvalue()
    return out


def md5(b):
    return hashlib.md5(b).hexdigest()


def coverage(img_bytes):
    """(尺寸, alpha 覆盖率, 非底色像素占比)。

    两个都要：
      * alpha 覆盖率 → G1 的字面要求（图不是透明空壳）；
      * 非底色占比   → 真正有内容（整张图刷成一块底色时 alpha 仍是 100%）。
    """
    img = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
    base = img.getpixel((0, 0))
    total = float(img.size[0] * img.size[1])
    opaque = 0
    diff = 0
    # getdata() 在 Pillow 14 会移除（Pillow 12 已开始 DeprecationWarning）；
    # get_flattened_data() 从 Pillow 11 起才有，所以两条路都留。
    if hasattr(img, "get_flattened_data"):
        px_iter = img.get_flattened_data()
    else:
        px_iter = img.getdata()
    for px in px_iter:
        if px[3] > 200:
            opaque += 1
        if px[:3] != base[:3]:
            diff += 1
    return img.size, opaque / total, diff / total


def main(argv):
    check_only = "--check" in argv
    first = bake_all()
    second = bake_all()

    sizes = {name: Image.open(io.BytesIO(b)).size for name, b in first.items()}
    bad_size = [n for n, sz in sizes.items()
                if sz != (400, 300) and sz != (1200, 900)]

    identical = all(md5(first[n]) == md5(second[n]) for n in first)

    manifest = {"idempotent": identical, "files": {}, "sizes": {},
                "alpha": {}, "altered": {}}
    for name in sorted(first):
        cov_size, alpha_cov, altered = coverage(first[name])
        manifest["files"][name] = md5(first[name])
        manifest["sizes"][name] = list(cov_size)
        manifest["alpha"][name] = round(alpha_cov, 4)
        manifest["altered"][name] = round(altered, 4)
        print("%-28s %4dx%-4d md5=%s  alpha=%5.1f%%  altered=%5.1f%%"
              % (name, cov_size[0], cov_size[1], md5(first[name]),
                 alpha_cov * 100.0, altered * 100.0))

    print("IDEMPOTENT=%s BAD_SIZE=%d FILES=%d" % (identical, len(bad_size), len(first)))

    if check_only:
        ok = True
        for name, digest in manifest["files"].items():
            path = os.path.join(OUT_DIR, name)
            if not os.path.exists(path):
                print("MISSING %s" % name)
                ok = False
                continue
            with open(path, "rb") as f:
                if md5(f.read()) != digest:
                    print("STALE   %s" % name)
                    ok = False
        print("CHECK=%s" % ("OK" if ok else "FAIL"))
        return 0 if ok else 1

    os.makedirs(OUT_DIR, exist_ok=True)
    for name, data in first.items():
        with open(os.path.join(OUT_DIR, name), "wb") as f:
            f.write(data)

    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")

    print("WROTE %d -> %s" % (len(first), os.path.relpath(OUT_DIR, ROOT)))
    print("MANIFEST %s" % os.path.relpath(MANIFEST, ROOT))
    return 0 if (identical and not bad_size) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))