import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
sys.argv=["x"]
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
d=m.LOOKS[("m2","a2_1951")]
orig=dict(d)
d["skin_hi"]=[(255,0,0),(255,0,0),(255,0,0)]
d["skin"]=[(0,255,0),(0,255,0),(0,255,0),(0,255,0)]
t=m.build("m2","a2_1951"); p=t.load()
red=sum(1 for y in range(64) for x in range(32) if p[x,y][3] and p[x,y][0]>200 and p[x,y][1]<80 and p[x,y][2]<80)
grn=sum(1 for y in range(64) for x in range(32) if p[x,y][3] and p[x,y][1]>200 and p[x,y][0]<80)
print("RED(skin_hi)=",red,"GREEN(skin)=",grn)
d.clear(); d.update(orig)
