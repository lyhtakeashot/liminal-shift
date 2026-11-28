import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
s=s.replace('def remap(im, cols, rp):','def remap(im, cols, rp, ymin=0):',1)
s=s.replace("""    for y in range(S):
        for x in range(S):
            r, g, b, a = p[x, y]
            if a == 0 or (r, g, b) not in cols:
                continue""","""    for y in range(ymin, S):
        for x in range(S):
            r, g, b, a = p[x, y]
            if a == 0 or (r, g, b) not in cols:
                continue""",1)
s=s.replace("    remap(im, set(CLOTH), cloth)","    # 头部（y<14）不参与衣料重映射：原画头顶有若干像素的色值恰好落在 CLOTH 集合里，\n    # 一起重映射会在脑袋上糊一块外套色，读成\"头盔上的补丁\"。\n    remap(im, set(CLOTH), cloth, ymin=14)",1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
