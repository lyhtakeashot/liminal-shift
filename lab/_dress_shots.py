"""D5 顶视图：装饰草稿 v1 后的五帧用地鸟瞰（150×112 格，1 格 = 32px）。

改自 lab/_map_render2.py（只改：输出到 lab/_shots/dress_a*.png、把本次新装饰
单独高亮成洋红描边、补画 house 的墙格）。原脚本不画 house，本文件补上，
否则「空房是否摆在空地上」在图上根本看不出来。

用法： python lab/_dress_shots.py
"""
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont

d = json.load(open("data/frames.json", encoding="utf-8"))
npc = json.load(open("data/npc.json", encoding="utf-8"))["npcs"]
houses = {h["id"]: h for h in json.load(open("_ref/houses/houses_data.json", encoding="utf-8"))}

W, H = d["world"]["width"], d["world"]["height"]
TILE = 32
SC = 0.30
PAD = 58
iw, ih = int(W * SC), int(H * SC)
F = r"C:\Windows\Fonts\NotoSansSC-VF.ttf"
font = ImageFont.truetype(F, 13)
small = ImageFont.truetype(F, 11)
big = ImageFont.truetype(F, 19)
tiny = ImageFont.truetype(F, 10)
os.makedirs("lab/_shots", exist_ok=True)

NEW = (236, 72, 160)  # 本次新装饰的高亮色


def col(c, default=(120, 120, 120)):
    if not c:
        return default
    c = c.lstrip("#")
    if len(c) == 8:      # #RRGGBBAA：顶视图不画 alpha，只取 RGB
        c = c[:6]
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def is_new(s):
    """本次新装饰：山/围栏都带 note；空房是 id 以 empty_ 开头的 house。"""
    if s.get("type") == "house":
        return str(s.get("id", "")).startswith("empty_")
    return "note" in s


def wall_cells(h, pos):
    """house_shape.gd 的 grid_of 复刻：只取 '#' 墙格（世界格坐标）。"""
    lot = h["lot"]
    x0, y0, x1, y1 = lot
    w, hh = x1 - x0 + 1, y1 - y0 + 1
    g = [[" "] * w for _ in range(hh)]
    for wing in h.get("wings", []):
        wx, wy, ww, wh = wing
        for yy in range(wy + 1, wy + wh - 1):
            for xx in range(wx + 1, wx + ww - 1):
                g[yy][xx] = "."
    for p in h.get("partitions", []):
        px1, py1, px2, py2 = int(p[0]), int(p[1]), int(p[2]), int(p[3])
        if px1 == px2:
            for yy in range(min(py1, py2), max(py1, py2) + 1):
                if 0 <= yy < hh and 0 <= px1 < w:
                    g[yy][px1] = "#"
        else:
            for xx in range(min(px1, px2), max(px1, px2) + 1):
                if 0 <= py1 < hh and 0 <= xx < w:
                    g[py1][xx] = "#"
    for yy in range(hh):
        for xx in range(w):
            if g[yy][xx] == ".":
                continue
            near = False
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = yy + dy, xx + dx
                if 0 <= ny < hh and 0 <= nx < w and g[ny][nx] == ".":
                    near = True
            if near:
                g[yy][xx] = "#"
    bx0 = int(pos[0]) // TILE
    by0 = int(pos[1]) // TILE
    out = []
    for yy in range(hh):
        for xx in range(w):
            if g[yy][xx] == "#":
                out.append((bx0 + x0 + xx, by0 + y0 + yy))
    return out


for idx, f in enumerate(d["frames"], 1):
    img = Image.new("RGB", (iw + PAD * 2, ih + PAD * 2 + 40), (26, 28, 26))
    dr = ImageDraw.Draw(img)

    def T(p):
        return (PAD + int(p[0] * SC), PAD + int(p[1] * SC))

    dr.rectangle([PAD, PAD, PAD + iw, PAD + ih], fill=col(f.get("ground"), (110, 122, 76)))

    # 1) 宅基地（无 label、非 road、非 solid 的大块）
    for s in f["shapes"]:
        if s["type"] == "rect" and not s.get("label") and not s.get("road") and not s.get("solid"):
            x, y, w, h = s["rect"]
            if w * h >= 20000:
                dr.rectangle([T((x, y)), T((x + w, y + h))], fill=(146, 132, 96), outline=(70, 62, 44))
    # 2) 路面
    for s in f["shapes"]:
        if s["type"] == "rect" and s.get("road"):
            x, y, w, h = s["rect"]
            dr.rectangle([T((x, y)), T((x + w, y + h))], fill=(154, 150, 142))
        elif s["type"] == "polygon" and "路" in (s.get("label") or ""):
            pts = [T(p) for p in s["points"]]
            if len(pts) >= 3:
                dr.polygon(pts, fill=(154, 150, 142))
    # 3) 有 label 的地物（河/坝/山/围栏…）
    for s in f["shapes"]:
        lab = s.get("label") or ""
        if s["type"] == "polygon" and lab and "路" not in lab:
            pts = [T(p) for p in s["points"]]
            if len(pts) >= 3:
                dr.polygon(pts, fill=col(s.get("color"), (90, 120, 140)))
                if is_new(s):
                    dr.line(pts + [pts[0]], fill=NEW, width=1)
        elif s["type"] == "rect" and lab:
            x, y, w, h = s["rect"]
            dr.rectangle([T((x, y)), T((x + w, y + h))], fill=col(s.get("color"), (120, 100, 70)),
                         outline=(24, 20, 16))
        elif s["type"] == "circle":
            cx, cy = s["center"]
            rr = s["radius"]
            dr.ellipse([T((cx - rr, cy - rr)), T((cx + rr, cy + rr))],
                       fill=col(s.get("color"), (120, 120, 120)), outline=(24, 20, 16))
    # 4) 房屋：lot 虚线框 + 墙格实画（原脚本不画 house）
    for s in f["shapes"]:
        if s["type"] != "house":
            continue
        hid = str(s.get("id", ""))
        h = houses.get(hid)
        if not h:
            continue
        lot = h["lot"]
        px, py = s["pos"]
        ax, ay = T((px + lot[0] * TILE, py + lot[1] * TILE))
        bx, by = T((px + (lot[2] + 1) * TILE, py + (lot[3] + 1) * TILE))
        dr.rectangle([ax, ay, bx, by], outline=(92, 78, 60))
        for gx, gy in wall_cells(h, s["pos"]):
            a = T((gx * TILE, gy * TILE))
            b = T(((gx + 1) * TILE, (gy + 1) * TILE))
            dr.rectangle([a, b], fill=(70, 54, 40) if not is_new(s) else (120, 60, 96))
        dr.text((ax + 2, ay - 12), hid, fill=(210, 200, 170) if not is_new(s) else NEW, font=tiny)

    # 网格
    for gx in range(0, W // TILE + 1, 10):
        x = PAD + int(gx * TILE * SC)
        dr.line([(x, PAD), (x, PAD + ih)], fill=(72, 76, 72))
        if gx % 20 == 0:
            dr.text((x - 8, PAD + ih + 6), str(gx), fill=(160, 160, 150), font=small)
    for gy in range(0, H // TILE + 1, 10):
        y = PAD + int(gy * TILE * SC)
        dr.line([(PAD, y), (PAD + iw, y)], fill=(72, 76, 72))
        if gy % 20 == 0:
            dr.text((PAD - 30, y - 6), str(gy), fill=(160, 160, 150), font=small)

    # 热点 / 旁听 / NPC / 起点
    for h in f["hotspots"]:
        x, y = T(h["pos"])
        dr.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(255, 214, 102), width=2)
        dr.text((x + 6, y + 2), h["title"], fill=(255, 214, 102), font=small)
    for z in f.get("hearsay", []):
        x, y = T(z["at"])
        rr = z["radius"] * SC
        dr.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(120, 200, 255), width=1)
    for n in npc:
        if n["frame"] != f["id"]:
            continue
        x, y = T(n["pos"])
        dr.rectangle([x - 5, y - 10, x + 5, y], fill=(240, 120, 140), outline=(20, 20, 20))
    if f["id"] == d["start_frame"]:
        x, y = T(d["start_pos"])
        dr.line([x - 9, y, x + 9, y], fill=(255, 255, 255), width=2)
        dr.line([x, y - 9, x, y + 9], fill=(255, 255, 255), width=2)
        dr.text((x + 11, y + 4), "start", fill=(255, 255, 255), font=small)

    nm = sum(1 for s in f["shapes"] if is_new(s) and s.get("label") == "崖")
    nw = sum(1 for s in f["shapes"] if is_new(s) and s.get("label") == "坡肩")
    nf = sum(1 for s in f["shapes"] if is_new(s) and s.get("label") == "围栏")
    nh = sum(1 for s in f["shapes"] if is_new(s) and s.get("type") == "house")
    dr.text((PAD, 18),
            f"{f['id']}  {f['year']}   形状{len(f['shapes'])}  新装饰：崖{nm} 坡肩{nw} 围栏{nf} 空房{nh}（洋红=新增）",
            fill=(240, 236, 220), font=big)
    leg = [((146, 132, 96), "宅基地/院"), ((154, 150, 142), "路"), ((63, 95, 110), "河"),
           ((96, 74, 58), "旧建筑墙"), (NEW, "本次新增"), ((124, 180, 120), "树/田")]
    lx = PAD + iw - 470
    for i, (c1, t) in enumerate(leg):
        dr.rectangle([lx + i * 78, 18, lx + i * 78 + 12, 30], fill=c1, outline=(200, 200, 200))
        dr.text((lx + i * 78 + 15, 17), t, fill=(210, 206, 196), font=tiny)
    dr.text((PAD, ih + PAD + 24), "坐标单位：格（1 格 = 32px）｜下轴 = gx 列，左轴 = gy 行",
            fill=(150, 150, 150), font=small)
    p = f"lab/_shots/dress_a{idx}.png"
    img.save(p)
    print(p)