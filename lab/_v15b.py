import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
def fillet(W,T,side):
    rows={}
    for gy in range(90-T,90):
        v=(90-(gy+0.5))/T          # 从南带向上量：下=0(宽) 上=1(窄)
        s=math.sqrt(max(0.0,1.0-v*v))
        jit=0.6*s*(1.0-s)*math.sin(gy*1.9+side*2.0)   # 两端收敛为 0 的不规则
        dd=W*s+jit
        if side==0: rows[gy]=max(13,min(28,int(round(13+dd))))
        else:       rows[gy]=min(136,max(111,int(round(136-dd))))
    return rows
sw=fillet(15,15,0); se=fillet(15,15,1)
print("SW:",sw); print("SE:",se)
def polyR(gy0,gy1,rows,gx0):
    pts=[[gx0*S,gy0*S]]
    for gy in range(gy0,gy1+1):
        x=rows[gy]
        if gy==gy0 or rows[gy-1]!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([gx0*S,(gy1+1)*S]); return pts
def polyL(gy0,gy1,rows,gx1):
    pts=[[(gx1+1)*S,gy0*S]]
    for gy in range(gy0,gy1+1):
        x=rows[gy]
        if gy==gy0 or rows[gy-1]!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([(gx1+1)*S,(gy1+1)*S]); return pts
gy0,gy1=75,89
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if "v1" not in str(s.get("note",""))[:3]]
    fr["shapes"].append({"type":"polygon","points":polyR(gy0,gy1,sw,13),"solid":True,"label":"崖","color":"#5d5346","note":"v15b 相切圆角 左下"})
    fr["shapes"].append({"type":"polygon","points":polyL(gy0,gy1,se,135),"solid":True,"label":"崖","color":"#5d5346","note":"v15b 相切圆角 右下"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ok")
