import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()

ear_fn = '''def ear(im, mask, skin_ramp, rows=(9, 10), depth=2):
    """在发际线挖一只耳朵：取该行最右的头发像素，往左 depth px 涂皮肤，
    最后一像素用更暗一档当耳廓阴影。主角原画是及耳长发，耳朵被盖住了；
    短发版必须把耳位露出来，否则读成"戴帽子的蘑菇头"。
    """
    p = im.load()
    mid = skin_ramp[min(len(skin_ramp) - 1, len(skin_ramp) // 2)]
    dk = skin_ramp[max(0, len(skin_ramp) // 2 - 1)]
    for r in rows:
        hs = [x for (x, y) in mask if y == r]
        if not hs:
            continue
        hx = max(hs)
        for k in range(depth):
            x = hx - k
            if x < 0:
                break
            c = dk if k == depth - 1 else mid
            p[x, r] = (c[0], c[1], c[2], 255)


def short_hair('''
s=s.replace("def short_hair(", ear_fn, 1)

old_call = '''    if d.get("short_hair"):
        short_hair(im, hair_mask, cloth, cut_y=d.get("cut_y", 13))'''
new_call = '''    if d.get("short_hair"):
        short_hair(im, hair_mask, cloth, cut_y=d.get("cut_y", 11))
        ear(im, hair_mask, desat(d["skin"], 0.34), rows=d.get("ear_rows", (9, 10)))'''
assert old_call in s
s=s.replace(old_call,new_call,1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("patched ear")
