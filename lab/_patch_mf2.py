import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
s=s.replace("def male_face(im, skin_ramp, ear_dark=None):","def male_face(im, skin_ramp, hair_mask, ear_dark=None):",1)
s=s.replace("""            if q[3] == 0 or q[:3] not in HAIR:
                continue""","""            # 不能再用颜色判"这是不是头发"——此处头发已被 remap 成新色阶，
            # 拿原画色集合去比必然全不命中（ear() 就栽在这上面）。
            # 用原画算出来的 hair_mask。
            if q[3] == 0 or not hair_mask[x, r]:
                continue""",1)
s=s.replace("        male_face(im, ramp(*desat(d[\"skin\"], 0.34)))","        male_face(im, ramp(*desat(d[\"skin\"], 0.34)), hair_mask)",1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("patched")
