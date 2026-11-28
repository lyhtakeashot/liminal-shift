import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
RSE=26; RSW=16
def widths(R):
    out={}
    for gy in range(90-R,90):
        dy=(gy+0.5)-(90-R)
        w=R-math.sqrt(max(0.0,R*R-dy*dy))
        jit=0.7*(w/max(1.0,R))*math.sin(gy*2.3)
        out[gy]=max(0.0,min(float(R),w+jit))
    return out
WSW=widths(RSW); WSE=widths(RSE)
sw={gy:max(13,min(30,int(round(13+v)))) for gy,v in WSW.items()}
se={gy:min(136,max(96,int(round(136-v)))) for gy,v in WSE.items()}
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
    fr["shapes"].append({"type":"polygon","points":[[0,8*S],[13*S,8*S],[13*S,112*S],[0,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v18 山体 西带"})
    fr["shapes"].append({"type":"polygon","points":[[136*S,5*S],[150*S,5*S],[150*S,112*S],[136*S,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v18 山体 东带"})
    fr["shapes"].append({"type":"polygon","points":[[0,90*S],[150*S,90*S],[150*S,112*S],[0,112*S]],"solid":True,"label":"崖","color":"#5d5346","note":"v18 山体 南带"})
    fr["shapes"].append({"type":"polygon","points":polyR(sw,13,90-RSW,89),"solid":True,"label":"崖","color":"#5d5346","note":"v18 四分之一圆角 左下 R16"})
    fr["shapes"].append({"type":"polygon","points":polyL(se,135,90-RSE,89),"solid":True,"label":"崖","color":"#5d5346","note":"v18 四分之一圆角 右下 R26"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
# 冲突检查：右下新增区 gx96..135 / gy64..89 内是否有 house / hotspot / npc / 路
bad=[]
for fr in d["frames"]:
    for s in fr["shapes"]:
        t=s.get("type")
        if t=="house":
            x,y=s.get("pos",[0,0]); gx,gy=x//S,y//S
            if 96<=gx<=135 and 64<=gy<=89: bad.append((fr["id"],"house",s.get("id"),gx,gy))
    for h in fr.get("hotspots",[]):
        gx,gy=h["pos"][0]//S,h["pos"][1]//S
        if 96<=gx<=135 and 64<=gy<=89: bad.append((fr["id"],"hotspot",h.get("id"),gx,gy))
npc=json.load(open("data/npc.json",encoding="utf-8"))
for n in (npc.get("npcs") or npc):
    x,y=n["pos"]; gx,gy=x//S,y//S
    if 96<=gx<=135 and 64<=gy<=89: bad.append((n.get("frame"),"npc",n["id"],gx,gy))
print("CONFLICT",bad if bad else "none")
