import sys,json
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"
d=json.load(open(P,encoding="utf-8"))
S=32
def sq(gx,gy,note):
    x0,y0=gx*S,gy*S;x1,y1=(gx+9)*S,(gy+9)*S
    return {"type":"polygon","points":[[x0,y0],[x1,y0],[x1,y1],[x0,y1]],
            "solid":True,"label":"崖","color":"#5d5346","note":note}
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if "v11 试验方块" not in str(s.get("note",""))]
    fr["shapes"].append(sq(13,81,"v11 试验方块 左下 9x9（贴合西带与南带）"))
    fr["shapes"].append(sq(127,81,"v11 试验方块 右下 9x9（贴合东带与南带）"))
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("flush squares: SW gx13..21/gy81..89 ; SE gx127..135/gy81..89")
