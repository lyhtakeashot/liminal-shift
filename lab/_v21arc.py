import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
RSW=16; RSE=46
def base(R,gy):
    dy=(gy+0.5)-(90-R)
    return R-math.sqrt(max(0.0,R*R-dy*dy))
def env(t):  # 两端收敛
    return math.sin(math.pi*max(0.0,min(1.0,t)))**0.6
def se_rows():
    rows={}
    for gy in range(90-RSE,90):
        w=base(RSE,gy); t=w/RSE
        # 两个尺度的大起伏（正负都允许 → 凹进/凸出）
        lobe=3.6*math.sin(gy*0.31+0.6)+1.6*math.sin(gy*0.83+2.2)
        w2=w+env(t)*lobe
        rows[gy]=w2
    # 三处外伸的岩嘴（纵向也有起伏：这几行额外顶出去）
    spurs=[(58,62,3.5),(70,74,4.5),(81,84,3.0)]
    for a,b,amt in spurs:
        for gy in range(a,b+1):
            if gy in rows:
                t=(gy-a+1)/max(1,(b-a+2))
                rows[gy]+=amt*math.sin(math.pi*t)
    return rows
def sw_rows():
    rows={}
    for gy in range(90-RSW,90):
        w=base(RSW,gy); t=w/RSW
        rows[gy]=w+env(t)*(1.4*math.sin(gy*0.9+1.0))
    return rows
SE=se_rows(); SW=sw_rows()
se={gy:min(136,max(86,int(round(136-v)))) for gy,v in SE.items()}
sw={gy:max(13,min(30,int(round(13+v)))) for gy,v in SW.items()}
print("SE:",se)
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
    fr["shapes"].append({"type":"polygon","points":[[0,8*S],[13*S,8*S],[13*S,112*S],[0,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v21 山体 西带"})
    fr["shapes"].append({"type":"polygon","points":[[136*S,5*S],[150*S,5*S],[150*S,112*S],[136*S,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v21 山体 东带"})
    fr["shapes"].append({"type":"polygon","points":[[0,90*S],[150*S,90*S],[150*S,112*S],[0,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v21 山体 南带"})
    fr["shapes"].append({"type":"polygon","points":polyR(sw,13,90-RSW,89),"solid":True,"label":"崖","color":"#5d5346","note":"v21 圆角 左下 R16"})
    fr["shapes"].append({"type":"polygon","points":polyL(se,135,90-RSE,89),"solid":True,"label":"崖","color":"#5d5346","note":"v21 圆角 右下 R46 多尺度起伏+岩嘴"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ok")
