import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_hero_edit.py"
t=open(p,encoding="utf-8").read()

# 用"保留头发形状、只换材质"替换"抹掉重画矩形"
new_head = '''HAIR_COLS = {(47, 38, 26), (72, 53, 27), (88, 69, 47), (106, 76, 54),
             (132, 112, 86), (167, 145, 120), (193, 177, 143)}


def tint_hair(im, ramp):
    """只把"头发像素"按亮度映射到新材质的四阶，形状和阴影全保留。"""
    px = im.load()
    hs = [(x, y) for y in range(0, 9) for x in range(W)
          if px[x, y][3] > 0 and px[x, y][:3] in HAIR_COLS]
    if not hs:
        return
    ls = sorted(lum(px[x, y]) for x, y in hs)
    lo, hi = ls[len(ls) // 10], ls[-max(1, len(ls) // 10)]
    for x, y in hs:
        l = lum(px[x, y])
        k = (l - lo) / max(1.0, hi - lo)
        k = max(0.0, min(1.0, k))
        pos = k * (len(ramp) - 1)
        i0 = int(pos); i1 = min(i0 + 1, len(ramp) - 1)
        f = pos - i0
        a, b = ramp[i0], ramp[i1]
        put(im, x, y, (int(a[0] + (b[0] - a[0]) * f),
                       int(a[1] + (b[1] - a[1]) * f),
                       int(a[2] + (b[2] - a[2]) * f)))


def headscarf(im):
    """灰头巾：头发换灰布 + 顶部一道折痕 + 后脑垂布到肩。"""
    tint_hair(im, [(96, 94, 88), (128, 126, 119), (158, 156, 148), (188, 186, 178)])
    px = im.load()
    for x in range(12, 20):
        if px[x, 2][3] > 0:
            put(im, x, 2, (96, 94, 88))
    for y in range(0, 4):
        for x in range(10, 22):
            if px[x, y][3] > 0:
                put(im, x, y, (150, 148, 140))
    for y in range(5, 17):
        put(im, 21, y, (128, 126, 119))
        put(im, 22, y, (104, 102, 96))
    for x in range(19, 23):
        put(im, x, 16, (96, 94, 88))


def strawhat(im):
    """草帽：头发换草色 + 宽帽檐。"""
    tint_hair(im, [(150, 126, 78), (176, 150, 96), (206, 180, 126), (228, 204, 152)])
    px = im.load()
    for x in range(4, 28):
        put(im, x, 5, (192, 166, 112))
    for x in range(5, 27):
        put(im, x, 6, (150, 126, 78))
    for x in range(7, 25):
        put(im, x, 4, (222, 198, 146))
    for x in range(12, 21):
        put(im, x, 4, (120, 96, 60))       # 帽带
    for x in range(10, 22):
        if px[x, 3][3] > 0:
            put(im, x, 3, (206, 180, 126))


def whitehair(im):
    """白发。"""
    tint_hair(im, [(150, 150, 148), (182, 182, 178), (212, 212, 206), (242, 242, 234)])


def bun(im):
    """黑发 + 盘髻。"""
    tint_hair(im, [(28, 24, 28), (44, 38, 42), (64, 56, 60), (88, 78, 82)])
    for y in range(0, 3):
        for x in range(17, 22):
            put(im, x, y, (44, 38, 42))
    put(im, 18, 0, (64, 56, 60)); put(im, 19, 0, (64, 56, 60))


def cropped(im):
    """短寸头：深棕。"""
    tint_hair(im, [(32, 26, 20), (50, 40, 30), (72, 58, 44), (98, 80, 60)])


'''

start=t.index("def headscarf(im, hi=")
end=t.index("def beard(im):")
t=t[:start]+new_head+t[end:]

# 修正 is_hair 误伤皮肤：只用于 beard 的皮肤检测，保留
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("rewritten head funcs")
