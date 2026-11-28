import re
p=r"scripts\world_view.gd"
lines=open(p,encoding="utf-8").read().split("\n")
out=[]
for i,l in enumerate(lines):
    if "_draw_label" in l or "SHOW_LABEL" in l or "DEBUG" in l:
        out.append("%d| %s"%(i+1,l.rstrip()))
open(r"lab\_v8_lbl.txt","w",encoding="utf-8").write("\n".join(out))
