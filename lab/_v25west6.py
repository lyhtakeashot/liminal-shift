import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
GY0,GY1=8,94
R0,R1=50,54
def wob(gy):
    return int(round(max(-1.0,min(1.0,0.95*math.sin(gy*0.47)+0.35*math.sin(gy*1.31)))))
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if s.get("note") not in ("v25 tunnel west",)]
    for s in list(fr["shapes"]):
        if s.get("label")!="崖": continue
        pts=[(p[0],p[1]) for p in s["points"]]
        xs=[p[0] for p in pts]
        if min(xs)<=S and max(xs)<=20*S:
            fr["shapes"].remove(s)
    rows={gy:10+wob(gy) for gy in range(GY0,GY1)}
    # 隧道：四行统一退 1 格，黑格 1 格深
    E=max(rows[gy] for gy in range(R0,R1))
    for gy in range(R0,R1): rows[gy]=E+1
    pts=[[0,GY0*S]]
    for gy in range(GY0,GY1):
        x=rows[gy]
        if gy==GY0 or rows[gy-1]!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([0,GY1*S])
    fr["shapes"].append({"type":"polygon","points":pts,"solid":True,"label":"崖","color":"#5d5346","note":"v25 山体 西带"})
    fr["shapes"].append({"type":"polygon","points":[[E*S,R0*S],[(E+1)*S,R0*S],[(E+1)*S,R1*S],[E*S,R1*S]],
                         "solid":True,"label":"隧道","color":"#000000","note":"v25 tunnel west"})
    print(fr["id"],"west band rebuilt, E=",E,"pts",len(pts))
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
