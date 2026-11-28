import sys
sys.stdout.reconfigure(encoding="utf-8")
src=open("lab/_npc_auth3.py",encoding="utf-8").read()
t=src

# 1) 眼睛：1px 宽、2 行高 + 眉 + 眼袋
t=t.replace('''def eyes(s, x1, x2, y):
    s.p(x1, y, OUT); s.p(x2, y, OUT)
    s.p(x1, y + 1, SKIN_D); s.p(x2, y + 1, SKIN_D)''',
'''def eyes(s, x1, x2, y):
    for x in (x1, x2):
        s.p(x, y, OUT); s.p(x, y + 1, OUT)
        s.p(x, y - 1, SKIN_D)          # 眉/眼窝
    s.p(x1 + 1, y + 2, SKIN_D)         # 鼻影
    s.p(x2, y + 3, SKIN_S)''')

# 2) 躯干：肩帽 + 脖子 + V 领
t=t.replace('''    s.h(top, cx - w0, cx + w0, t(c, 1.12))''',
'''    s.h(top, cx - w0 - 1, cx + w0 + 1, t(c, 1.12))   # 肩帽
    for x in (cx - w0 - 1, cx + w0 + 1):
        s.p(x, top + 1, t(c, 0.8))
    s.h(top - 1, cx - 1, cx + 1, SKIN_S)              # 脖子
    s.p(cx - 2, top, SKIN_S); s.p(cx + 2, top, SKIN_S)''')

# 3) 补丁收小、压暗
t=t.replace("s.r(19, 17, 21, 19, (46, 58, 86, 255))","s.r(19, 18, 20, 19, (44, 54, 80, 255))")
t=t.replace("s.r(11, 17, 13, 18, (136, 112, 68, 255))","s.r(11, 18, 12, 19, (132, 108, 64, 255))")
t=t.replace("s.r(11, 17, 13, 19, (64, 80, 56, 255))","s.r(11, 18, 12, 19, (62, 78, 54, 255))")
t=t.replace("s.r(10, 17, 12, 18, (58, 74, 52, 255))","s.r(11, 18, 12, 19, (58, 74, 52, 255))")

# 4) 头收窄 1px
for a,b in [("head(s, cy, 12, 6, cx=15)","head(s, cy, 12, 5, cx=15)"),
            ("head(s, 1, 12, 6, cx=16)","head(s, 1, 12, 5, cx=16)"),
            ("head(s, 1, 12, 7, cx=16)","head(s, 1, 12, 6, cx=16)"),
            ("head(s, 4, 11, 6, cx=14)","head(s, 4, 11, 5, cx=14)"),
            ("head(s, 2, 11, 6, cx=16)","head(s, 2, 11, 5, cx=16)")]:
    t=t.replace(a,b)
open("lab/_npc_auth4.py","w",encoding="utf-8",newline="\n").write(t)
print("v4 written")
