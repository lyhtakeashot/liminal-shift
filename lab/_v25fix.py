import sys,json,copy
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
R0,R1,WANT=50,54,136
a4=[f for f in d["frames"] if f["id"]=="a4_2001"][0]
a5=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
cliffs=[copy.deepcopy(s) for s in a4["shapes"] if s.get("label")=="崖"]
def left_edges(pts,gy):
    yc=gy*S+16.0; n=len(pts); out=[]
    for i in range(n):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
        if abs(x1-x2)<0.01 and min(y1,y2)<=yc<=max(y1,y2): out.append(x1)
    return out
for s in cliffs:
    pts=[(float(p[0]),float(p[1])) for p in s["points"]]
    ys=[p[1] for p in pts]; xs=[p[0] for p in pts]
    gy0=int(min(ys)//S); gy1=int(max(ys)//S)
    rows={}
    for gy in range(gy0,gy1):
        e=left_edges(pts,gy)
        if e: rows[gy]=int(round(min(e)/S))
    if not rows or min(rows.values())<120: continue   # 只动东侧（崖带/圆角）
    hit=any(gy in rows and rows[gy]<=135 for gy in range(R0,R1))
    if not hit: continue
    for gy in range(R0,R1):
        if gy in rows: rows[gy]=WANT
    xmax=max(xs); new=[[xmax,gy0*S]]
    for gy in range(gy0,gy1):
        x=rows[gy]
        if gy==gy0 or rows[gy-1]!=x: new.append([x*S,gy*S])
        new.append([x*S,(gy+1)*S])
    new.append([xmax,gy1*S]); s["points"]=new
    print("patched east poly, pts",len(new))
a5["shapes"]=[s for s in a5["shapes"] if s.get("label") not in ("崖","隧道")]+cliffs
a5["shapes"].append({"type":"polygon","points":[[135*S,R0*S],[136*S,R0*S],[136*S,R1*S],[135*S,R1*S]],
                     "solid":True,"label":"隧道","color":"#000000","note":"v25 tunnel mouth"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
