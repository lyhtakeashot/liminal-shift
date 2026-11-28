import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_redo.py"
t=open(p,encoding="utf-8").read()

# 1) 明暗只打"下+右"，左上保持本色（主角是平涂，不是圆柱渲染）
old_shade_start=t.index("def shade(c, ramp, tag")
old_shade_end=t.index("def outline(im")
new_shade='''def shade(c, ramp, tag, light_side="left"):
    """平涂 + 只压右下：上/左边缘提亮，下/右边缘压暗，中间保持本色。"""
    pts = [k for k, v in c.tag.items() if v == tag]
    if not pts:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    for x, y in pts:
        if y >= y1 or x >= x1:
            c.put(x, y, ramp[0], tag)
        elif y == y0 or x == x0:
            c.put(x, y, ramp[2], tag)
        else:
            c.put(x, y, ramp[1], tag)


'''
t=t[:old_shade_start]+new_shade+t[old_shade_end:]

# 2) 腿/脚重做：中间留 2 列透明缝，脚是方头靴
old_leg_start=t.index("    kind = s[\"leg\"]\n\n    if kind == \"robe\":")
old_leg_end=t.index("    # 躯干：肩 3..12")
new_leg='''    kind = s["leg"]

    if kind == "robe":
        for y in range(21, 29):
            w = 4 + (y - 21) // 3
            span(c, y, 8 - w, 7 + w, legc[1], "leg")
        span(c, 29, 4, 11, legc[1], "leg")
    else:
        for y in range(23, 30):
            span(c, y, 4, 6, legc[1], "leg")
            span(c, y, 9, 11, legc[1], "leg")
    # 方头布鞋：两只，各 4 宽
    span(c, 30, 3, 6, shoe[1], "shoe")
    span(c, 31, 3, 6, shoe[1], "shoe")
    span(c, 30, 9, 12, shoe[1], "shoe")
    span(c, 31, 9, 12, shoe[1], "shoe")
    if kind == "robe":
        span(c, 30, 4, 11, legc[1], "leg")

'''
t=t[:old_leg_start]+new_leg+t[old_leg_end:]

# 3) 裤腿比上衣暗，别再糊成一块
t=t.replace('''    for y in range(23, 30):
        span(c, y, 4, 6, legc[1], "leg")''','''    for y in range(23, 30):
        span(c, y, 4, 6, legc[0], "leg")''')
t=t.replace('''            span(c, y, 9, 11, legc[1], "leg")''','''            span(c, y, 9, 11, legc[0], "leg")''')

# 4) 去掉腮红（和主角不一个画风），嘴收成 1 格
t=t.replace('''    c.put(4, 8, (226, 162, 146))
    c.put(11, 8, (212, 150, 136))''','''    c.put(7, 8, (196, 140, 124))''')
t=t.replace('''    c.put(7, 9, (198, 134, 120))
    c.put(8, 9, (198, 134, 120))''','''    c.put(7, 9, (176, 112, 100))''')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched")
