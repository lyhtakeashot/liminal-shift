import io
t=io.open(r"tools\bake_world_scene.gd",encoding="utf-8").read().split("\n")
out=[]
for i,l in enumerate(t[:60]): out.append("%d| %s"%(i+1,l.rstrip()))
out.append("... total %d lines"%len(t))
io.open(r"lab\_v8_bake.txt","w",encoding="utf-8").write("\n".join(out))
