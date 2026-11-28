import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
def rect_note(x0,y0,x1,y1,note):
    return {"type":"polygon","points":[[x0*S,y0*S],[x1*S,y0*S],[x1*S,y1*S],[x0*S,y1*S]],
            "solid":True,"label":"崖","color":"#5d5346","note":note}
def fillet(W,T,side,p=1.25):
    rows={}
    for gy in range(90-T,90):
        v=(90-(gy+0.5))/T
        base=(1.0-v)**p
        jit=0.9*base*(1-base)*math.sin(gy*2.1+side*2.0)
        dd=W*base+jit
        rows[gy]=(max(13,min(29,int(round(13+dd)))) if side==0
                  else min(136,max(110,int(round(136-dd)))))
    return rows
sw=fillet(16,16,0); se=fillet(16,16,1)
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
    fr["shapes"].append(rect_note(0,8,13,112,"v16 山体 西带"))
    fr["shapes"].append(rect_note(136,5,150,112,"v16 山体 东带"))
    fr["shapes"].append(rect_note(0,90,150,112,"v16 山体 南带"))
    fr["shapes"].append({"type":"polygon","points":polyR(sw,13,74,89),"solid":True,"label":"崖","color":"#5d5346","note":"v16 渐变圆角 左下"})
    fr["shapes"].append({"type":"polygon","points":polyL(se,135,74,89),"solid":True,"label":"崖","color":"#5d5346","note":"v16 渐变圆角 右下"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ok sw",sw,"\nse",se)
