p=r"scripts\world_view.gd"
lines=open(p,encoding="utf-8").read().split("\n")
out=[]
for i,l in enumerate(lines):
    if "yard" in l.lower() or "院" in l or "wall_courtyard" in l:
        out.append("%d| %s"%(i+1,l.rstrip()))
open(r"lab\_v8_yard.txt","w",encoding="utf-8").write("\n".join(out))
