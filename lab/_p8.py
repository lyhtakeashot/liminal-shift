import sys, re
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_redo.py"
t=open(p,encoding="utf-8").read()
start=t.index("def build_body(c, s):")
end=t.index("def build(cid):")
new='''def build_body(c, s):
    """腿 → 脚 → 躯干 → 臂。肩宽、腰收、腿长一点，别让头吃掉身子。"""
    top, legc, shoe = s["top"], s["legc"], s["shoe"]
    kind = s["leg"]

    if kind == "robe":
        for y in range(21, 30):
            w = 4 + (y - 21) // 3
            span(c, y, 8 - w, 7 + w, legc[1], "leg")
        span(c, 30, 4, 11, legc[1], "leg")
    else:
        lw = 3 if kind == "wide" else 2
        for y in range(23, 30):
            span(c, y, 4, 3 + lw, legc[1], "leg")
            span(c, y, 12 - lw, 11, legc[1], "leg")
    # 脚
    fx = 4 if kind != "robe" else 5
    span(c, 30, fx - 1, fx + 2, shoe[1], "shoe")
    span(c, 31, fx - 1, fx + 2, shoe[1], "shoe")
    span(c, 30, 11 - fx - 1, 11 - fx + 2, shoe[1], "shoe")
    span(c, 31, 11 - fx - 1, 11 - fx + 2, shoe[1], "shoe")

    # 躯干：肩 3..12 → 腰 4..11 → 胯 4..11
    for y in range(12, 23):
        if y <= 15:
            x0, x1 = 3, 12
        elif y <= 20:
            x0, x1 = 4, 11
        else:
            x0, x1 = 4, 11
        span(c, y, x0, x1, top[1], "top")
    span(c, 12, 4, 11, top[2], "top")            # 肩线高光
    span(c, 13, 5, 10, top[1], "top")

    # 臂：贴在两侧，比躯干暗
    pose = s["pose"]
    for y in range(14, 21):
        c.put(2, y, top[0], "armL")
        c.put(3, y, top[0], "armL")
        c.put(12, y, top[0], "armR")
        c.put(13, y, top[0], "armR")
    if pose == "folded":
        span(c, 19, 5, 10, top[0], "armL")
        span(c, 20, 5, 10, top[0], "armL")
    else:
        c.put(2, 21, s["skin"][1], "hand")
        c.put(3, 21, s["skin"][1], "hand")
        c.put(12, 21, s["skin"][0], "hand")
        c.put(13, 21, s["skin"][0], "hand")

    # 门襟 / 扣子（拉开材质层次）
    if s["ts"] == "coat":
        for y in range(13, 22):
            c.put(7, y, top[0], "top")
        for y in (15, 18):
            c.put(8, y, top[2], "top")
    elif s["ts"] == "jacket":
        span(c, 21, 4, 11, top[0], "top")
        c.put(7, 14, top[2], "top")
        c.put(7, 16, top[2], "top")

    if s.get("apron"):
        ap = s["apron"]
        for y in range(18, 25):
            span(c, y, 6, 9, ap[1], "apron")
        span(c, 17, 6, 9, ap[2], "apron")


def build_head(c, s):
    skin, hair = s["skin"], s["hair"]
    style, hat = s["ha"], s.get("hat")

    # 脸：椭圆 中心(7.5, 6.2) rx3.9 ry5.0 → y1..11, x4..11
    for y, x0, x1 in ellipse_rows(6.2, 5.0, 7.5, 3.9):
        span(c, y, x0, x1, skin[1], "skin")
    span(c, 10, 6, 9, skin[0], "skin")

    def cap(dy=0.0, ry=5.6, rx=4.3, bottom=3):
        for y, x0, x1 in ellipse_rows(6.2 - dy, ry, 7.5, rx):
            if y <= bottom:
                span(c, y, x0, x1, hair[1], "hair")

    if style == "scarf":
        cap(bottom=3)
        for y in range(3, 13):
            c.put(4, y, hair[1], "hair")
            c.put(11, y, hair[0], "hair")
        span(c, 12, 4, 5, hair[0], "hair")
        span(c, 13, 4, 4, hair[0], "hair")
        c.put(11, 12, hair[0], "hair")
    elif style == "bun":
        cap(bottom=3)
        for y in range(3, 9):
            c.put(4, y, hair[1], "hair")
            c.put(11, y, hair[0], "hair")
        span(c, 0, 10, 12, hair[1], "hair")
        c.put(13, 1, hair[0], "hair")
        c.put(9, 0, hair[2], "hair")
    elif style == "cropped":
        cap(bottom=2, ry=5.2)
        for y in range(2, 6):
            c.put(4, y, hair[0], "hair")
            c.put(11, y, hair[0], "hair")
    elif style == "white_long":
        cap(bottom=4)
        for y in range(4, 12):
            c.put(4, y, hair[1], "hair")
            c.put(11, y, hair[0], "hair")
        span(c, 12, 4, 5, hair[1], "hair")
    elif style == "white_short":
        cap(bottom=3)
        for y in range(3, 7):
            c.put(4, y, hair[1], "hair")
            c.put(11, y, hair[0], "hair")

    if hat == "straw":
        span(c, 2, 1, 14, (198, 172, 116), "hat")
        span(c, 3, 2, 13, (168, 144, 92), "hat")
        for y in (0, 1):
            span(c, y, 5, 10, (206, 180, 126), "hat")
        span(c, 1, 5, 10, (148, 124, 76), "hat")

    # 五官
    c.put(6, 5, hair[0])
    c.put(9, 5, hair[0])
    for ex in (5, 9):
        c.put(ex, 6, (250, 246, 240))
        c.put(ex + 1, 6, (118, 60, 72))
        c.put(ex, 7, (236, 230, 224))
        c.put(ex + 1, 7, (148, 86, 94))
    c.put(7, 9, (198, 134, 120))
    c.put(8, 9, (198, 134, 120))
    c.put(4, 8, (226, 162, 146))
    c.put(11, 8, (212, 150, 136))

    if s.get("beard"):
        b = s["beard"]
        for y in range(9, 13):
            span(c, y, 5, 10, b[1], "beard")
        span(c, 13, 6, 9, b[1], "beard")
        span(c, 12, 7, 8, b[0], "beard")

    if s.get("cane"):
        for y in range(13, 32):
            c.put(13, y, (128, 96, 62), "cane")
        c.put(12, 12, (150, 116, 78), "cane")


'''
t=t[:start]+new+t[end:]
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("rewritten")
