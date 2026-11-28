import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
BACK=94            # 南带顶边：gy90 -> gy94，与院墙/院子留 5 格缓冲
RSW=20; RSE=50; WB=10
def wob(gy,ph):
    v=0.95*math.sin(gy*0.47+ph)+0.35*math.sin(gy*1.31+ph*2)
    return int(round(max(-1.0,min(1.0,v))))
west={gy:WB+wob(gy,0.4) for gy in range(8,BACK)}
east={gy:136-wob(gy,1.9) for gy in range(5,BACK)}
def base(R,gy,b):
    dy=(gy+0.5)-(b-R); return R-math.sqrt(max(0.0,R*R-dy*dy))
def env(t): return math.sin(math.pi*max(0.0,min(1.0,t)))**0.6
se_r={}
for gy in range(BACK-RSE,BACK):
    w=base(RSE,gy,BACK); t=w/RSE
    se_r[gy]=w+env(t)*(3.6*math.sin(gy*0.31+0.6)+1.6*math.sin(gy*0.83+2.2))
for a,b,amt in [(BACK-36,BACK-32,3.5),(BACK-24,BACK-20,4.5),(BACK-13,BACK-10,3.0)]:
    for gy in range(a,b+1):
        if gy in se_r:
            t=(gy-a+1)/max(1,(b-a+2)); se_r[gy]+=amt*math.sin(math.pi*t)
sw_r={}
for gy in range(BACK-RSW,BACK):
    w=base(RSW,gy,BACK); t=w/RSW
    sw_r[gy]=w+env(t)*(1.4*math.sin(gy*0.9+1.0))
se={gy:min(136,max(86,int(round(136-v)))) for gy,v in se_r.items()}
sw={gy:max(WB-1,min(WB+17,int(round(WB+v)))) for gy,v in sw_r.items()}
print("南带顶边 gy",BACK,"；左下首行",min(sw),"右下首行",min(se))
def band_west(rows,gy0,gy1):
    pts=[[0,gy0*S]]
    for gy in range(gy0,gy1):
        x=rows[gy]
        if gy==gy0 or rows[gy-1]!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([0,gy1*S]); return pts
def band_east(rows,gy0,gy1):
    pts=[[150*S,gy0*S]]
    for gy in range(gy0,gy1):
        x=rows[gy]
        if gy==gy0 or rows[gy-1]!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([150*S,gy1*S]); return pts
def polyR(rows,gx0,gy0,gy1):
    pts=[[gx0*S,gy0*S]]
    for gy in range(gy0,gy1+1):
        x=rows[gy]
        if gy==gy0 or rows[gy-1]!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([gx0*S,(gy1+1)*S]); return pts
def polyL(rows,gx1,gy0,gy1):
    pts=[[(gx1+1)*S,gy0*S]]
    for gy in range(gy0,gy1+1):
        x=rows[gy]
        if gy==gy0 or rows[gy-1]!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([(gx1+1)*S,(gy1+1)*S]); return pts
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if s.get("label")!="崖"]
    fr["shapes"].append({"type":"polygon","points":band_west(west,8,BACK),"solid":True,"label":"崖","color":"#5d5346","note":"v24 山体 西带"})
    fr["shapes"].append({"type":"polygon","points":band_east(east,5,BACK),"solid":True,"label":"崖","color":"#5d5346","note":"v24 山体 东带"})
    fr["shapes"].append({"type":"polygon","points":[[0,BACK*S],[150*S,BACK*S],[150*S,112*S],[0,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v24 山体 南带 顶边下移 4 格"})
    fr["shapes"].append({"type":"polygon","points":polyR(sw,WB,BACK-RSW,BACK-1),"solid":True,"label":"崖","color":"#5d5346","note":"v24 圆角 左下"})
    fr["shapes"].append({"type":"polygon","points":polyL(se,135,BACK-RSE,BACK-1),"solid":True,"label":"崖","color":"#5d5346","note":"v24 圆角 右下"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ok")
