import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_redo.py"
t=open(p,encoding="utf-8").read()

# 腿：整块 + 中缝深色线（alpha 缝会被描边吃掉，看着就是一条腿）
a=t.index('    if kind == "robe":\n        for y in range(21, 29):')
b=t.index('    # 躯干：肩 3..12')
t=t[:a]+'''    if kind == "robe":
        for y in range(21, 29):
            w = 4 + (y - 21) // 3
            span(c, y, 8 - w, 7 + w, legc[1], "leg")
        span(c, 29, 4, 11, legc[1], "leg")
    else:
        for y in range(23, 30):
            span(c, y, 4, 11, legc[1], "leg")
        for y in range(24, 30):
            c.put(8, y, legc[0], "leg")       # 中缝
    span(c, 30, 3, 7, shoe[1], "shoe")
    span(c, 31, 3, 7, shoe[1], "shoe")
    span(c, 30, 8, 12, shoe[1], "shoe")
    span(c, 31, 8, 12, shoe[1], "shoe")
    c.put(8, 30, shoe[0], "shoe")
    c.put(8, 31, shoe[0], "shoe")

'''+t[b:]

# 臂：外侧臂亮、与躯干之间留 1 格深缝
t=t.replace('''    for y in range(14, 21):
        c.put(2, y, top[0], "armL")
        c.put(3, y, top[0], "armL")
        c.put(12, y, top[0], "armR")
        c.put(13, y, top[0], "armR")''',
'''    for y in range(14, 21):
        c.put(2, y, top[1], "armL")
        c.put(3, y, top[0], "armL")          # 与躯干的深缝
        c.put(12, y, top[0], "armR")
        c.put(13, y, top[1], "armR")''')

# 头：脸收窄，头发盖到眉上，加刘海
t=t.replace("for y, x0, x1 in ellipse_rows(6.2, 5.0, 7.5, 3.9):",
            "for y, x0, x1 in ellipse_rows(6.2, 4.9, 7.5, 3.6):")
t=t.replace("        span(c, 10, 6, 9, skin[0], \"skin\")",
            "        span(c, 10, 7, 9, skin[0], \"skin\")")
t=t.replace('''    def cap(dy=0.0, ry=5.6, rx=4.3, bottom=3):''',
'''    def cap(dy=0.0, ry=5.6, rx=4.3, bottom=3):''')
t=t.replace('''            if y <= bottom:
                span(c, y, x0, x1, hair[1], "hair")''',
'''            if y <= bottom:
                span(c, y, x0, x1, hair[1], "hair")
        span(c, bottom + 1, 5, 10, hair[1], "hair")   # 刘海''')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched")
