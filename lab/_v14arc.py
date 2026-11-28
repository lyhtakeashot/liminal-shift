import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
def rows_sw(a,b):
    r={}
    for gy in range(90-b,90):
        v=(90-(gy+0.5))/b
        if v>1.0: r[gy]=13; continue
        u=math.sqrt(max(0.0,1.0-v*v))
        j=0.045*math.sin(gy*2.3)          # 轻微不规则，端点仍收敛到 0
        x=13+ (a*(u+j))
        r[gy]=max(13,min(27,int(round(x))))
    return r
def rows_se(a,b):
    r={}
    for gy in range(90-b,90):
        v=(90-(gy+0.5))/b
        if v>1.0: r[gy]=136; continue
        u=math.sqrt(max(0.0,1.0-v*v))
        j=0.045*math.sin(gy*2.1+0.7)
        x=136-(a*(u+j))
        r[gy]=min(136,max(112,int(round(x))))
    return r
a1,b1=14,15; a2,b2=16,15
sw=rows_sw(a1,b1); se=rows_se(a2,b2)
print("SW 行宽(gx13..x):",sw)
print("SE 行宽(x..gx135):",se)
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
gy0=90-b1; gy1=89
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if "v13" not in str(s.get("note","")) and "v14" not in str(s.get("note",""))]
    fr["shapes"].append({"type":"polygon","points":polyR(gy0,gy1,sw,13),"solid":True,"label":"崖","color":"#5d5346","note":"v14 弧角 左下 a14 b15"})
    fr["shapes"].append({"type":"polygon","points":polyL(gy0,gy1,se,135),"solid":True,"label":"崖","color":"#5d5346","note":"v14 弧角 右下 a16 b15"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ok")
