import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
s=s.replace('def ear(im, skin_ramp, rows=(9, 10), depth=2):','def ear(im, skin_cols, skin_ramp, rows=(9, 10), depth=2):',1)
s=s.replace('            if q[3] > 0 and (q[:3] in SKIN or q[:3] in SKIN_HI):','            if q[3] > 0 and q[:3] in skin_cols:',1)
old='        ear(im, desat(d["skin"], 0.34), rows=d.get("ear_rows", (9, 10)))'
new='''        var_skin = set(ramp(*desat(d["skin"], 0.34))) | set(ramp(*desat(d["skin_hi"], 0.30)))
        ear(im, var_skin, desat(d["skin"], 0.34), rows=d.get("ear_rows", (9, 10)))'''
if old not in s:
    # 变量声明位置可能不同，打印当前行
    print([l for l in s.splitlines() if 'ear(im' in l])
    raise SystemExit(1)
s=s.replace(old,new,1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
