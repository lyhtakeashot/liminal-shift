import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"
d=json.load(open(P,encoding="utf-8"))
S=32
def carve(cx,cy,gx0,gy0,R):
    cells=[]
    for gx in range(gx0,gx0+9):
        for gy in range(gy0,gy0+9):
            if (gx+0.5-cx)**2+(gy+0.5-cy)**2 > R*R:
                cells.append((gx,gy))
    return cells
def to_polys(cells,note):
    rows={}
    for gx,gy in cells: rows.setdefault(gy,[]).append(gx)
    rects=[]
    for gy,xs in rows.items():
        xs.sort();i=0
        while i<len(xs):
            j=i
            while j+1<len(xs) and xs[j+1]==xs[j]+1: j+=1
            rects.append((xs[i],gy,xs[j]-xs[i]+1)); i=j+1
    out=[]
    for (x,y,w) in rects:
        out.append({"type":"polygon",
          "points":[[x*S,y*S],[(x+w)*S,y*S],[(x+w)*S,(y+1)*S],[x*S,(y+1)*S]],
          "solid":True,"label":"崖","color":"#5d5346","note":note})
    return out
n=0
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if "v11 试验方块" not in str(s.get("note","")) and "v12 弧角" not in str(s.get("note",""))]
    sw=carve(21.5,80.5,13,81,9.0)   # 圆心在方块外的上方（场内）
    se=carve(126.5,80.5,127,81,9.0) # 圆心在方块外的上方（场内）
    fr["shapes"]+=to_polys(sw,"v12 弧角 左下（圆心在场内 (21.5,80.5) R9）")
    fr["shapes"]+=to_polys(se,"v12 弧角 右下（圆心在场内 (126.5,80.5) R9）")
    n+=1
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("carved frames",n,"sw cells",len(sw),"se cells",len(se))
