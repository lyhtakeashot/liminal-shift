import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
RSW=16; RSE=46; WB=10
def wob(gy,ph):
    v=0.95*math.sin(gy*0.47+ph)+0.35*math.sin(gy*1.31+ph*2)
    return int(round(max(-1.0,min(1.0,v))))
west={gy:WB+wob(gy,0.4) for gy in range(8,112)}
east={gy:136-wob(gy,1.9) for gy in range(5,112)}
print("west 采样:",{g:west[g] for g in range(8,40,4)})
print("east 采样:",{g:east[g] for g in range(5,40,4)})
def base(R,gy):
    dy=(gy+0.5)-(90-R); return R-math.sqrt(max(0.0,R*R-dy*dy))
def env(t): return math.sin(math.pi*max(0.0,min(1.0,t)))**0.6
se_r={}
for gy in range(90-RSE,90):
    w=base(RSE,gy); t=w/RSE
    se_r[gy]=w+env(t)*(3.6*math.sin(gy*0.31+0.6)+1.6*math.sin(gy*0.83+2.2))
for a,b,amt in [(58,62,3.5),(70,74,4.5),(81,84,3.0)]:
    for gy in range(a,b+1):
        if gy in se_r:
            t=(gy-a+1)/max(1,(b-a+2)); se_r[gy]+=amt*math.sin(math.pi*t)
sw_r={}
for gy in range(90-RSW,90):
    w=base(RSW,gy); t=w/RSW
    sw_r[gy]=w+env(t)*(1.4*math.sin(gy*0.9+1.0))
se={gy:min(136,max(86,int(round(136-v)))) for gy,v in se_r.items()}
sw={gy:max(WB-1,min(WB+17,int(round(WB+v)))) for gy,v in sw_r.items()}
def band_west(rows,gy0,gy1):
    pts=[[0,gy0*S]]
    for gy in range(gy0,gy1):
        x=rows[gy]
        if gy==gy0 or rows[gy-1]!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([0,(gy1)*S]); return pts
def band_east(rows,gy0,gy1):
    pts=[[150*S,gy0*S]]
    for gy in range(gy0,gy1):
        x=rows[gy]
        if gy==gy0 or rows[gy-1]!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([150*S,(gy1)*S]); return pts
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
    fr["shapes"].append({"type":"polygon","points":band_west(west,8,112),"solid":True,"label":"崖","color":"#5d5346","note":"v23 山体 西带 起伏±1"})
    fr["shapes"].append({"type":"polygon","points":band_east(east,5,112),"solid":True,"label":"崖","color":"#5d5346","note":"v23 山体 东带 起伏±1"})
    fr["shapes"].append({"type":"polygon","points":[[0,90*S],[150*S,90*S],[150*S,112*S],[0,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v23 山体 南带"})
    fr["shapes"].append({"type":"polygon","points":polyR(sw,WB,90-RSW,89),"solid":True,"label":"崖","color":"#5d5346","note":"v23 圆角 左下 R16"})
    fr["shapes"].append({"type":"polygon","points":polyL(se,135,90-RSE,89),"solid":True,"label":"崖","color":"#5d5346","note":"v23 圆角 右下 R46"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ok")
