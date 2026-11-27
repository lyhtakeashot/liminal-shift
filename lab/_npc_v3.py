"""NPC 贴图 v3：在主角像素上「改剪影」，不只是换配色。

v2（lab/_npc_from_hero.py）只换颜色 ⇒ 六个人是同一具身体换衣服：
合身外套 + 长靴的剪影放在 1926 农妇身上就不对。这一版在换色的基础上加
剪影操作（宽裤/头巾结/草帽/斗笠/胡子/围裙/拐杖），每人 3 个可辨特征，
仍在主角的像素网格上改 ⇒ 画风仍由原画保证。

    python lab/_npc_v3.py            # 预览
    python lab/_npc_v3.py --write    # 写 assets/npc/<id>.png
"""

import sys
import os
import importlib.util

sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image

_spec = importlib.util.spec_from_file_location("npc2", os.path.join(os.path.dirname(__file__), "_npc_from_hero.py"))
npc2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(npc2)

SRC = npc2.SRC
BASE_FRAME = npc2.BASE_FRAME
PREVIEW = r"lab/_shots/_npc_v3.png"

# 剪影操作（每人最多三项，1 格见方下能看出来的只有这几类）
#   trousers: "wide" 补裤裆成宽裤 / "split" 保留两条腿只加宽
#   head: scarf 头巾 / straw 草帽 / cap 布帽 / none
#   extra: beard 胡子 / apron 围裙 / cane 拐杖 / bun 发髻 / shawl 披肩
OPS = {
    "w1": dict(trousers="split", head="scarf", extra="apron"),
    "w2": dict(trousers="split", head="bun", extra="apron"),
    "m1": dict(trousers="split", head="straw", extra="none"),
    "m2": dict(trousers="split", head="cap", extra="none"),
    "w3": dict(trousers="split", head="none", extra="cane"),
    "m3": dict(trousers="split", head="cap", extra="beard"),
}


def opaque(im, x, y):
    if x < 0 or y < 0 or x > 31 or y > 31:
        return False
    return im.getpixel((x, y))[3] > 127


def row_span(im, y):
    xs = [x for x in range(32) if opaque(im, x, y)]
    return (min(xs), max(xs)) if xs else None


def put(im, x, y, c):
    if 0 <= x < 32 and 0 <= y < 32:
        im.putpixel((x, y), c + (255,))


def mid_dark(cfg):
    return cfg["dark"][0] if len(cfg["dark"]) else (60, 60, 60)


def apply_ops(im, cfg, ops):
    line = (6, 15, 6)
    trou = mid_dark(cfg)
    trou_lo = tuple(max(0, v - 14) for v in trou)

    # ---- 腿：宽裤 / 加宽 ----
    if ops["trousers"] == "wide":
        for y in range(24, 32):
            sp = row_span(im, y)
            if not sp:
                continue
            a, b = sp
            for x in range(a, b + 1):
                if not opaque(im, x, y):
                    put(im, x, y, trou)
            # 中缝一道暗线，别让下半身糊成一块砖
            cx = (a + b) // 2
            if y >= 27:
                put(im, cx, y, trou_lo)
    else:  # split：两条腿各向外加 1px，裤脚更宽
        for y in range(25, 32):
            sp = row_span(im, y)
            if not sp:
                continue
            a, b = sp
            for x, cc in ((a - 1, trou), (b + 1, trou)):
                if not opaque(im, x, y):
                    put(im, x, y, cc)

    # ---- 上衣放宽 1px（原来太合身，像现代外套） ----
    for y in range(16, 25):
        sp = row_span(im, y)
        if not sp:
            continue
        a, b = sp
        for x in (a - 1, b + 1):
            if not opaque(im, x, y):
                put(im, x, y, cfg["light"][0])

    cfg["_line"] = line
    cfg["_trou"] = trou

    # ---- 头 ----
    h = ops["head"]
    scarf_l = cfg["hair"][2]
    scarf_m = cfg["hair"][1]
    scarf_d = cfg["hair"][0]
    if h == "scarf":
        # 头巾：把头发整块换成巾色，再在脑后打一个结
        for y in range(0, 14):
            for x in range(0, 32):
                if not opaque(im, x, y):
                    continue
                p = im.getpixel((x, y))[:3]
                g = npc2.LOOKUP.get(p + (255,))
                if g and g[0] == "hair":
                    put(im, x, y, scarf_m if g[1] < 5 else scarf_l)
        for y in range(6, 10):
            for x in range(7, 10):
                put(im, x, y, scarf_d if y == 6 else scarf_m)
        for x in range(11, 21):          # 包到下巴的勒带：这一笔才让它读成头巾
            put(im, x, 13, scarf_d)
    elif h == "bun":
        # 发髻：后脑加一团
        for y in range(4, 9):
            for x in range(6, 9):
                put(im, x, y, cfg["hair"][0] if x == 6 else cfg["hair"][1])
    elif h == "straw":
        straw_hi = (214, 190, 132)
        straw_md = (176, 148, 92)
        straw_lo = (128, 104, 62)
        for x in range(4, 29):                       # 帽檐
            put(im, x, 4, straw_md)
            put(im, x, 5, straw_lo)
        for x in range(9, 23):                       # 帽顶
            for y in range(1, 4):
                put(im, x, y, straw_hi if y < 3 else straw_md)
        put(im, 4, 4, line)
        put(im, 28, 4, line)
    elif h == "cap":
        cap_hi = (86, 86, 92)
        cap_lo = (52, 52, 58)
        for x in range(8, 25):
            for y in range(1, 5):
                put(im, x, y, cap_hi if y < 3 else cap_lo)
        for x in range(6, 27):                        # 帽檐往前伸
            put(im, x, 5, cap_lo)

    # ---- 附加特征 ----
    e = ops["extra"]
    if e == "beard":
        for y in range(11, 15):
            for x in range(11, 21):
                if not opaque(im, x, y):
                    continue
                p = im.getpixel((x, y))[:3]
                g = npc2.LOOKUP.get(p + (255,))
                if g and g[0] == "skin":
                    put(im, x, y, cfg["hair"][2] if y < 13 else cfg["hair"][1])
    elif e == "apron":
        ap_hi = (198, 190, 166)
        ap_lo = (158, 148, 122)
        ap_ed = (112, 104, 84)
        for y in range(18, 25):
            sp = row_span(im, y)
            if not sp:
                continue
            a, b = sp
            inset = 1 if y < 21 else 0
            for x in range(a + inset + 1, b - inset):
                if not opaque(im, x, y):
                    continue
                put(im, x, y, ap_lo if y == 24 else ap_hi)
            if y >= 21:      # 两侧暗边，让围裙有厚度
                for x in (a + 1, b - 1):
                    if opaque(im, x, y):
                        put(im, x, y, ap_ed)
    elif e == "cane":
        for y in range(17, 32):
            put(im, 5, y, (98, 72, 44))
        put(im, 6, 17, (98, 72, 44))
        put(im, 7, 17, (98, 72, 44))


def build(rid):
    cfg = dict(npc2.NPCS[rid])
    im = npc2.make(rid, cfg)
    # make() 已经是左右镜像过的（朝左），剪影操作在镜像后做 ⇒ 坐标按"朝左"写
    apply_ops(im, cfg, OPS[rid])
    return im


def main(argv):
    write = "--write" in argv
    ids = [a for a in argv if a in OPS] or list(OPS.keys())
    imgs = {rid: build(rid) for rid in ids}

    bg = (104, 116, 74)
    sheet = Image.open(SRC).convert("RGBA")
    hero = sheet.crop((BASE_FRAME * 32, 0, BASE_FRAME * 32 + 32, 32))
    cells = [("HERO", hero)] + [(rid.upper(), imgs[rid]) for rid in ids]
    S, pad = 6, 12
    w = len(cells) * (32 * S + pad) + pad
    h = 32 * S + pad * 2
    prev = Image.new("RGB", (w, h), bg)
    for i, (_, im) in enumerate(cells):
        tile = Image.new("RGBA", (32 * S, 32 * S), bg + (255,))
        tile.alpha_composite(im.resize((32 * S, 32 * S), Image.NEAREST))
        prev.paste(tile.convert("RGB"), (pad + i * (32 * S + pad), pad))
    os.makedirs(os.path.dirname(PREVIEW), exist_ok=True)
    prev.save(PREVIEW)
    print("preview ->", PREVIEW, prev.size)

    if write:
        os.makedirs(r"assets/npc", exist_ok=True)
        for rid, im in imgs.items():
            p = r"assets/npc/%s.png" % rid
            im.save(p)
            n = sum(1 for q in im.getdata() if q[3] > 127)
            print("write", p, "opaque=", n)
    print("DONE", len(imgs))


if __name__ == "__main__":
    main(sys.argv[1:])