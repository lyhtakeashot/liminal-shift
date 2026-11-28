import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
S=32.0
band=[s for s in fr["shapes"] if s.get("label")=="崖" and min(p[0] for p in s["points"])/S>100 and min(p[1] for p in s["points"])/S<60][0]
pts=[(p[0]/S,p[1]/S) for p in band["points"]]
print("east band points (x,y):", pts)
def rowmin(gy):
    y=gy+0.5; xs=[]
    n=len(pts)
    for i in range(n):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
        if (y1<=y<y2) or (y2<=y<y1):
            xs.append(x1+(x2-x1)*(y-y1)/(y2-y1))
    return round(min(xs),2) if xs else None
for gy in range(40,62):
    print(f"gy={gy:3d} east_left_edge={rowmin(gy)}")
