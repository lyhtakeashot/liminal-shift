import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
def prof(cx,cy,gy0,gy1,R,amp,side):
    """返回每行的边界列（side='R': 该行最右被占格; side='L': 最左被占格）"""
    out={}
    for gy in range(gy0,gy1+1):
        dy=gy+0.5-cy
        r2=R*R-dy*dy
        if r2<=0: 
            out[gy]=None; continue
        dx=math.sqrt(r2)
        j=math.sin(gy*1.7)*0.5+math.sin(gy*0.63+1.1)*0.5   # -1..1 确定性起伏
        d=dx+amp*j
        if side=='R': out[gy]=cx+d
        else: out[gy]=cx-d
    return out
def poly_right(gx0,gy0,gy1,rowmax):
    """左侧贴带、右侧为台阶的单多边形（格子坐标，取整）"""
    pts=[[gx0*S,gy0*S]]
    for gy in range(gy0,gy1+1):
        x=int(math.floor(rowmax[gy]))+1
        pts.append([x*S,gy*S]); pts.append([x*S,(gy+1)*S])
    pts.append([gx0*S,(gy1+1)*S])
    return pts
def poly_left(gx1,gy0,gy1,rowmin):
    pts=[[(gx1+1)*S,gy0*S]]
    for gy in range(gy0,gy1+1):
        x=int(math.ceil(rowmin[gy]))
        pts.append([x*S,gy*S]); pts.append([x*S,(gy+1)*S])
    pts.append([(gx1+1)*S,(gy1+1)*S])
    return pts
# 左下：块 gx13..27 / gy74..89，圆心场内 (31,72)，R=17
gy0,gy1=74,89
swm=prof(31.0,72.0,gy0,gy1,17.0,1.4,'R')
swm={gy:(27 if v is None else min(27.0,v)) for gy,v in swm.items()}
# 右下：块 gx112..135 / gy74..89，圆心场内 (108,72)，R=19
sem=prof(108.0,72.0,gy0,gy1,19.0,1.4,'L')
sem={gy:(112 if v is None else max(112.0,v)) for gy,v in sem.items()}
n=0
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if "v13" not in str(s.get("note","")) and "v12 弧角" not in str(s.get("note",""))]
    fr["shapes"].append({"type":"polygon","points":poly_right(13,gy0,gy1,swm),"solid":True,"label":"崖","color":"#5d5346","note":"v13 大弧角 左下（单多边形）"})
    fr["shapes"].append({"type":"polygon","points":poly_left(135,gy0,gy1,sem),"solid":True,"label":"崖","color":"#5d5346","note":"v13 大弧角 右下（单多边形）"})
    n+=1
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("frames",n)
print("SW 每行最右格:",{g:int(math.floor(v)) for g,v in swm.items()})
print("SE 每行最左格:",{g:int(math.ceil(v)) for g,v in sem.items()})
