import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
old='''    for r in rows:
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
            p[x, r] = (c[0], c[1], c[2], 255)'''
new='''    for r in rows:
        fx = -1
        for x in range(S):
            q = p[x, r]
            if q[3] > 0 and (q[:3] in SKIN or q[:3] in SKIN_HI):
                fx = x                      # 取**最右**的皮肤像素：角色朝左，耳朵在脸的右边
        if fx < 0:
            continue
        for k in range(depth):
            x = fx + 1 + k
            if x >= S:
                break
            c = dk if k == depth - 1 else mid
            p[x, r] = (c[0], c[1], c[2], 255)'''
assert old in s
s=s.replace(old,new,1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
