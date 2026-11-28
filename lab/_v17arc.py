import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
R=16
def widths():
    out={}
    for gy in range(90-R,90):
        dy=(gy+0.5)-(90-R)          # 0..R，相对圆弧圆心的高度
        w=R-math.sqrt(max(0.0,R*R-dy*dy))   # 四分之一圆：顶部收 0，底部收满 R
        jit=0.7*(w/max(1.0,R))*math.sin(gy*2.3)   # 起伏随宽度增长→两端自动为 0
        out[gy]=max(0.0,min(float(R),w+jit))
    return out
W=widths()
sw={gy:max(13,min(29,int(round(13+v)))) for gy,v in W.items()}
se={gy:min(136,max(110,int(round(136-v)))) for gy,v in W.items()}
print("w(原始格):",{g:round(v,2) for g,v in W.items()})
print("SW:",sw); print("SE:",se)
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
gy0,gy1=90-R,89
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if s.get("label")!="崖"]
    fr["shapes"].append({"type":"polygon","points":[[0,8*S],[(13)*S,8*S],[13*S,112*S],[0,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v17 山体 西带"})
    fr["shapes"].append({"type":"polygon","points":[[136*S,5*S],[150*S,5*S],[150*S,112*S],[136*S,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v17 山体 东带"})
    fr["shapes"].append({"type":"polygon","points":[[0,90*S],[150*S,90*S],[150*S,112*S],[0,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v17 山体 南带"})
    fr["shapes"].append({"type":"polygon","points":polyR(sw,13,gy0,gy1),"solid":True,"label":"崖","color":"#5d5346","note":"v17 四分之一圆角 左下 R16"})
    fr["shapes"].append({"type":"polygon","points":polyL(se,135,gy0,gy1),"solid":True,"label":"崖","color":"#5d5346","note":"v17 四分之一圆角 右下 R16"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("pts",len(polyR(sw,13,gy0,gy1)),len(polyL(se,135,gy0,gy1)))
