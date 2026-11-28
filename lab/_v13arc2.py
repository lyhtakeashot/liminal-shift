import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
def jit(gy): return math.sin(gy*1.9)*0.55+math.sin(gy*0.71+1.3)*0.45   # -1..1
def sw_rows(gy0,gy1):
    r={}
    for gy in range(gy0,gy1+1):
        dy=gy+0.5-73.5
        if abs(dy)>17.0: r[gy]=12; continue
        xb=28.5-math.sqrt(17.0*17.0-dy*dy)+1.3*jit(gy)
        r[gy]=max(12,min(27,int(math.floor(xb))))
    return r
def se_rows(gy0,gy1):
    r={}
    for gy in range(gy0,gy1+1):
        dy=gy+0.5-73.5
        if abs(dy)>19.0: r[gy]=136; continue
        xb=111.5+math.sqrt(19.0*19.0-dy*dy)+1.3*jit(gy)
        r[gy]=min(136,max(112,int(math.ceil(xb))))
    return r
gy0,gy1=74,89
sw=sw_rows(gy0,gy1); se=se_rows(gy0,gy1)
print("SW 行宽:",sw)
print("SE 行宽:",se)
def poly_right(gx0,gy0,gy1,rows):
    pts=[[gx0*S,gy0*S]]
    for gy in range(gy0,gy1+1):
        x=rows[gy]
        if rows.get(gy-1)!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([gx0*S,(gy1+1)*S])
    return pts
def poly_left(gx1,gy0,gy1,rows):
    pts=[[(gx1+1)*S,gy0*S]]
    for gy in range(gy0,gy1+1):
        x=rows[gy]
        if rows.get(gy-1)!=x: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
    pts.append([(gx1+1)*S,(gy1+1)*S])
    return pts
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if "v13" not in str(s.get("note",""))]
    fr["shapes"].append({"type":"polygon","points":poly_right(13,gy0,gy1,sw),"solid":True,"label":"崖","color":"#5d5346","note":"v13 大弧角 左下"})
    fr["shapes"].append({"type":"polygon","points":poly_left(135,gy0,gy1,se),"solid":True,"label":"崖","color":"#5d5346","note":"v13 大弧角 右下"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("SW pts",len(poly_right(13,gy0,gy1,sw)),"SE pts",len(poly_left(135,gy0,gy1,se)))
