import sys,re
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab/_npc_auth.py"
t=open(p,encoding="utf-8").read()

# 1) 全局顶光渐变：每个像素按 y 做明暗缩放，得到 cel-shaded 体积感
t=t.replace('''def outline(im):''','''def lit(im):
    """全局顶光：越靠上越亮、越靠下越暗，给平涂块面做出体积。"""
    im = im.copy(); px = im.load()
    ys = [y for y in range(H) for x in range(W) if px[x, y][3] > 0]
    if not ys:
        return im
    top, bot = min(ys), max(ys)
    span = max(bot - top, 1)
    for y in range(top, bot + 1):
        f = 1.10 - 0.26 * ((y - top) / span)      # 1.10 → 0.84
        for x in range(W):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            px[x, y] = (max(0, min(255, int(r * f))), max(0, min(255, int(g * f))),
                        max(0, min(255, int(b * f))), a)
    return im


def outline(im):''')
t=t.replace("        return outline(im)","        return outline(lit(im))")

# 2) 收窄躯干 + 给腿留缝
t=t.replace("s.rect(7, 14, 20, 22, NAVY)","s.rect(8, 14, 19, 22, NAVY)")
t=t.replace("s.rect(7, 14, 20, 14, NAVY2)","s.rect(8, 14, 19, 14, NAVY2)")
t=t.replace("s.rect(8, 23, 20, 29, NAVY2)","s.rect(8, 23, 19, 29, NAVY2)")
t=t.replace("s.rect(8, 23, 20, 23, NAVY)","s.rect(8, 23, 19, 23, NAVY)")
t=t.replace("s.rect(6, 17, 20, 23, OCHRE)","s.rect(7, 17, 19, 23, OCHRE)")
t=t.replace("s.rect(6, 24, 20, 24, BROWN)","s.rect(7, 24, 19, 24, BROWN)")
t=t.replace("s.rect(6, 15, 20, 23, GREEN)","s.rect(7, 15, 19, 23, GREEN)")
t=t.replace("s.rect(6, 15, 20, 15, GREEN2)","s.rect(7, 15, 19, 15, GREEN2)")
t=t.replace("s.rect(6, 23, 20, 23, BROWN)","s.rect(7, 23, 19, 23, BROWN)")
t=t.replace("s.rect(8, 24, 19, 29, (96, 92, 82, 255))","s.rect(8, 24, 19, 27, (96, 92, 82, 255))")
# 腿缝
t=t.replace("s.rect(8, 28, 19, 29, (150, 142, 124, 255))  # 卷起的浅色裤脚",
            "s.rect(13, 24, 14, 29, (70, 66, 58, 255))\n    s.rect(8, 28, 12, 29, (150, 142, 124, 255))\n    s.rect(15, 28, 19, 29, (150, 142, 124, 255))")
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched")
