import sys,json
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
R0,R1=50,54          # 行 50..53
BLACK_X=135          # 黑的这一格（主路延伸进来的 1 格）
WANT=136             # 崖体从 gx136 起
def left_edges(pts,gy):
    yc=gy*S+16.0; out=[]
    n=len(pts)
    for i in range(n):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
        if abs(x1-x2)<0.01 and min(y1,y2)<=yc<=max(y1,y2): out.append(x1)
    return out
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if s.get("label")!="隧道"]
    if fr["id"]!="a5_2026": continue
    for s in fr["shapes"]:
        if s.get("label")!="崖" or s.get("type")!="polygon": continue
        pts=[(float(p[0]),float(p[1])) for p in s["points"]]
        ys=[p[1] for p in pts]; xs=[p[0] for p in pts]
        if max(ys)<=(R0+1)*S or min(ys)>(R1-1)*S: continue
        touched=False
        for gy in range(R0,R1):
            e=left_edges(pts,gy)
            if e and min(e)/S <= BLACK_X:
                touched=True
        if not touched: continue
        # 逐行重建为台阶（右边界保留原 xmax，左侧抬到 WANT）
        gy0=int(min(ys)//S); gy1=int(max(ys)//S)
        rows={}
        for gy in range(gy0,gy1):
            e=left_edges(pts,gy)
            if e: rows[gy]=int(round(min(e)/S))
        for gy in range(R0,R1): rows[gy]=WANT
        xmax=max(xs)
        new=[[xmax,gy0*S]]
        for gy in range(gy0,gy1):
            x=rows[gy]
            if gy==gy0 or rows[gy-1]!=x: new.append([x*S,gy*S])
            new.append([x*S,(gy+1)*S])
        new.append([xmax,gy1*S])
        s["points"]=new
        print("patched poly xmin",min(xs)//S,"->", min(rows.values()), "rows",gy0,gy1,"pts",len(new))
    fr["shapes"].append({"type":"polygon","points":[[BLACK_X*S,R0*S],[(BLACK_X+1)*S,R0*S],[(BLACK_X+1)*S,R1*S],[BLACK_X*S,R1*S]],
                         "solid":True,"label":"隧道","color":"#000000","note":"v25 tunnel mouth"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("WROTE")
