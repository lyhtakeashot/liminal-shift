import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
start=s.index("def ear(")
end=s.index("def short_hair(")
new_ear = '''def ear(im, skin_ramp, rows=(9, 10), depth=2):
    """在发际线挖一只耳朵。

    定位口径：不是"最右的头发像素"（那是额前刘海，会在脑门上挖洞），
    而是**该行脸皮的左边界**（原画 SKIN/SKIN_HI 的下标），往左 depth px 涂皮肤，
    最左一像素用暗一档当耳廓阴影。这个位置正好落在头发与脸的接缝上。
    """
    p = im.load()
    mid = skin_ramp[min(len(skin_ramp) - 1, len(skin_ramp) // 2)]
    dk = skin_ramp[max(0, len(skin_ramp) // 2 - 1)]
    for r in rows:
        fx = -1
        for x in range(S):
            q = p[x, r]
            if q[3] > 0 and (q[:3] in SKIN or q[:3] in SKIN_HI):
                fx = x
                break
        if fx < depth:
            continue
        for k in range(depth):
            x = fx - 1 - k
            if x < 0:
                break
            c = dk if k == depth - 1 else mid
            p[x, r] = (c[0], c[1], c[2], 255)


'''
s = s[:start] + new_ear + s[end:]
s = s.replace('ear(im, hair_mask, desat(d["skin"], 0.34), rows=d.get("ear_rows", (9, 10)))',
              'ear(im, desat(d["skin"], 0.34), rows=d.get("ear_rows", (9, 10)))')
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
