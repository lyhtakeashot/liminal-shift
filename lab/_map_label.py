# -*- coding: utf-8 -*-
"""带标注的五帧顶视图：新增装饰（崖带/围栏/坡道）用显眼色勾出并编号标坐标。
用法: python lab/_map_label.py [frame_index ...]
"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont

S = 32
SC = 0.42
OX, OY = 90, 80


def font(sz):
    for p in ("assets/fonts/NotoSansSC-VF.ttf",
              "C:/Windows/Fonts/msyh.ttc",
              "C:/Windows/Fonts/arial.ttf"):
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            pass
    return ImageFont.load_default()


F_T, F_S = font(30), font(17)


def bbox_of(s):
    pts = s.get("points") or []
    if len(pts) >= 2 and isinstance(pts[0], list):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return min(xs) / S, min(ys) / S, max(xs) / S, max(ys) / S
    r = s.get("rect") or [0, 0, 0, 0]
    return r[0] / S, r[1] / S, (r[0] + r[2]) / S, (r[1] + r[3]) / S


def cluster(boxes, gap=8):
    used = [False] * len(boxes)
    out = []
    for i, b in enumerate(boxes):
        if used[i]:
            continue
        cur = list(b)
        used[i] = True
        changed = True
        while changed:
            changed = False
            for j, c in enumerate(boxes):
                if used[j]:
                    continue
                if not (c[0] > cur[2] + gap or c[2] < cur[0] - gap
                        or c[1] > cur[3] + gap or c[3] < cur[1] - gap):
                    cur = [min(cur[0], c[0]), min(cur[1], c[1]),
                           max(cur[2], c[2]), max(cur[3], c[3])]
                    used[j] = True
                    changed = True
        out.append(cur)
    return out


def render(idx):
    d = json.load(open("data/frames.json", encoding="utf-8"))
    f = d["frames"][idx]
    W, H = 4800, 3600
    cw, ch = int(W * SC), int(H * SC)
    im = Image.new("RGB", (cw + OX + 40, ch + OY + 40), (26, 26, 28))
    dr = ImageDraw.Draw(im)

    def px(x, y):
        return OX + x * SC, OY + y * SC

    def box(x0, y0, x1, y1):
        a = px(x0 * S, y0 * S)
        b = px(x1 * S, y1 * S)
        return (a[0], a[1], b[0], b[1])

    dr.rectangle(box(0, 0, W, H), fill=(104, 116, 84))

    for s in f["shapes"]:
        L = s.get("label", "")
        pts = s.get("points") or []
        if L == "河":
            if len(pts) >= 3:
                dr.polygon([px(p[0], p[1]) for p in pts], fill=(86, 116, 140))
            continue
        if L == "路":
            if len(pts) >= 3:
                dr.polygon([px(p[0], p[1]) for p in pts], fill=(146, 140, 124))
            else:
                x0, y0, x1, y1 = bbox_of(s)
                dr.rectangle(box(x0, y0, x1, y1), fill=(146, 140, 124))
            continue
        if L in ("崖", "坡肩", "围栏"):
            continue
        if len(pts) >= 3:
            dr.polygon([px(p[0], p[1]) for p in pts], fill=(150, 132, 96))
            continue
        x0, y0, x1, y1 = bbox_of(s)
        dr.rectangle(box(x0, y0, x1, y1),
                     fill=(120, 96, 64) if s.get("solid") else (176, 160, 120))

    groups = (("崖", (255, 60, 200), "崖带"), ("围栏", (120, 255, 120), "围栏"),
              ("坡肩", (255, 220, 70), "坡道"))
    for L, col, name in groups:
        items = [s for s in f["shapes"] if s.get("label") == L]
        if not items:
            continue
        for s in items:
            x0, y0, x1, y1 = bbox_of(s)
            dr.rectangle(box(x0, y0, x1, y1), outline=col, width=2)
        for k, cl in enumerate(cluster([bbox_of(s) for s in items])):
            cx = (cl[0] + cl[2]) / 2 * S
            cy = (cl[1] + cl[3]) / 2 * S
            tx, ty = px(cx, cy)
            tag = "%s%d gx%d-%d gy%d-%d" % (name, k + 1, round(cl[0]),
                                            round(cl[2]), round(cl[1]), round(cl[3]))
            tw = dr.textlength(tag, font=F_S)
            dr.rectangle((tx - 4, ty - 13, tx + tw + 4, ty + 14), fill=(16, 16, 18))
            dr.text((tx, ty - 11), tag, font=F_S, fill=col)

    dr.text((OX, 18), "%s  %d  —  粉=崖带  绿=围栏  黄=坡道" % (f["id"], f["year"]),
            font=F_T, fill=(240, 240, 240))
    for gx in range(0, 151, 10):
        a = px(gx * S, 0)
        dr.text((a[0] - 9, OY - 22), str(gx), font=F_S, fill=(215, 215, 215))
        dr.line([(a[0], OY), (a[0], OY + H * SC)], fill=(255, 255, 255, 22))
    for gy in range(0, 113, 10):
        a = px(0, gy * S)
        dr.text((OX - 40, a[1] - 8), str(gy), font=F_S, fill=(215, 215, 215))
        dr.line([(OX, a[1]), (OX + W * SC, a[1])], fill=(255, 255, 255, 22))

    p = "lab/_shots/labeled_%s.png" % f["id"]
    im.save(p)
    print(p, im.size)


if __name__ == "__main__":
    idxs = [int(x) for x in sys.argv[1:]] or [0, 4]
    for i in idxs:
        render(i)