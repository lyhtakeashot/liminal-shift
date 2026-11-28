import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def poly(cx,cy,w,h,label,color,solid,note):
    return {"type":"polygon","label":label,"color":color,"solid":solid,"note":note,
            "points":[[cx*S,cy*S],[(cx+w)*S,cy*S],[(cx+w)*S,(cy+h)*S],[cx*S,(cy+h)*S]]}
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if not (s.get("label")=="隧道" and str(s.get("note","")).startswith("v3"))]
    col = "#000000" if fr["id"]=="a5_2026" else "#00000000"
    fr["shapes"].append(poly(136,50,1,4,"隧道",col,True,"v38 mouth east 1cell"))
    # 东西两侧护肩（山体上下各 2 格）
    for cy in (48,54):
        fr["shapes"].append(poly(133,cy,2,2,"崖","#8f8f8f",True,"v38 jamb east"))
        fr["shapes"].append(poly(8,cy,2,2,"崖","#8f8f8f",True,"v38 jamb west"))
    fr["shapes"].append(poly(10,50,1,4,"隧道","#000000",True,"v38 mouth west 1cell"))
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("1-cell mouths + jambs")
