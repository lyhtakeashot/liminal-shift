import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
fn = '''HX_MALE = {6: 12, 7: 12, 8: 11, 9: 10, 10: 9, 11: 9, 12: 8}


def male_face(im, skin_ramp, ear_dark=None):
    """男性短发：把头部 y6..12 里"后脑"的头发改回脸皮，脸往后扩到发际线。

    为什么不能只"往下截断"：主角原画是及肩长发，脸只占最右三分之一，
    截断只是把下半截换成衣领色，多出一条横带，头发照样盖满整个头。
    做法是把每行发际线左侧的头发按**自身亮度**映射到肤色阶——保留原画的
    明暗结构，所以不会糊成一块平色；然后在发际线上挖耳朵。
    """
    p = im.load()
    n = len(skin_ramp)
    dark = ear_dark or skin_ramp[max(0, n // 2 - 1)]
    for r, hx in HX_MALE.items():
        for x in range(hx, 15):
            q = p[x, r]
            if q[3] == 0 or q[:3] not in HAIR:
                continue
            f = lum(q[:3]) / 255.0
            c = skin_ramp[min(n - 1, max(0, int(round(f * (n - 1)))))]
            p[x, r] = (c[0], c[1], c[2], 255)
        # 耳朵：贴在发际线左缘两像素
        for k in (1, 2):
            x = hx - k
            if 0 <= x < S and p[x, r][3] > 0 and r in (9, 10):
                p[x, r] = (dark[0], dark[1], dark[2], 255)


def short_hair('''
s=s.replace("def short_hair(", fn, 1)

old='''    if d.get("short_hair"):
        short_hair(im, hair_mask, cloth, cut_y=d.get("cut_y", 11))'''
new='''    if d.get("short_hair"):
        short_hair(im, hair_mask, cloth, cut_y=d.get("cut_y", 13))'''
assert old in s
s=s.replace(old,new,1)
old2='''        var_skin = set(ramp(*desat(d["skin"], 0.34))) | set(ramp(*desat(d["skin_hi"], 0.30)))
        ear(im, var_skin, desat(d["skin"], 0.34), rows=d.get("ear_rows", (9, 10)))'''
new2='''        male_face(im, ramp(*desat(d["skin"], 0.34)))'''
assert old2 in s
s=s.replace(old2,new2,1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
