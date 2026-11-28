import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
helper = '''def desat(cols, k=0.25):
    """肤色往自身亮度混一点，压掉饱和度 —— E4 门禁要求 1926~2001 四档平均 sat<=0.30，
    加深肤色会把 sat 顶上去（m1_a4 曾到 0.3075）。只动肤色，不动衣料。"""
    out = []
    for (r, g, b) in cols:
        l = int(0.299 * r + 0.587 * g + 0.114 * b)
        out.append((int(r + (l - r) * k), int(g + (l - g) * k), int(b + (l - b) * k)))
    return out


def short_hair('''
s=s.replace("def short_hair(", helper, 1)
s=s.replace('remap(im, set(SKIN), ramp(*d["skin"]))', 'remap(im, set(SKIN), ramp(*desat(d["skin"])))')
s=s.replace('remap(im, set(SKIN_HI), ramp(*d["skin_hi"]))', 'remap(im, set(SKIN_HI), ramp(*desat(d["skin_hi"], 0.2)))')
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("patched desat")
