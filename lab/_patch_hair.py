import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
old = """        if col is None:
            col = (mid[0], mid[1], mid[2], 255)
        p[x, y] = (col[0], col[1], col[2], 255)"""
new = """        if col is None:
            col = (mid[0], mid[1], mid[2], 255)
        # 后脑/肩膀这一块本来是背光面：往亮度混 30% 再压到 0.92，别把外套色的
        # 高饱和原样搬过来（E4 门禁按 HSV S=(max-min)/max 算，搬原色会顶破 0.30）
        l = 0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2]
        q = [int((col[i] + (l - col[i]) * 0.30) * 0.92) for i in range(3)]
        p[x, y] = (q[0], q[1], q[2], 255)"""
assert old in s
s=s.replace(old,new,1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
