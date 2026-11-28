import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()

# 1) short_hair 跳过皮肤色邻居（否则整行被涂成肉色横带）
old = """                q = p[xx, y]
                if q[3] > 0 and (xx, y) not in mask:
                    col = q
                    break"""
new = """                q = p[xx, y]
                if q[3] > 0 and (xx, y) not in mask and q[:3] not in SKIN and q[:3] not in SKIN_HI:
                    col = q
                    break"""
assert old in s
s = s.replace(old, new, 1)

# 2) ear 挪到肤色重映射之后，涂的是最终色
old_call = '''        short_hair(im, hair_mask, cloth, cut_y=d.get("cut_y", 11))
        ear(im, hair_mask, desat(d["skin"], 0.34), rows=d.get("ear_rows", (9, 10)))'''
new_call = '''        short_hair(im, hair_mask, cloth, cut_y=d.get("cut_y", 11))'''
assert old_call in s
s = s.replace(old_call, new_call, 1)

old_skin = '''    if d.get("skin_hi"):
        remap(im, set(SKIN_HI), ramp(*desat(d["skin_hi"], 0.30)))'''
new_skin = '''    if d.get("skin_hi"):
        remap(im, set(SKIN_HI), ramp(*desat(d["skin_hi"], 0.30)))
    if d.get("short_hair"):
        ear(im, hair_mask, desat(d["skin"], 0.34), rows=d.get("ear_rows", (9, 10)))'''
assert old_skin in s
s = s.replace(old_skin, new_skin, 1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("patched")
