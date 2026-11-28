import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def poly(cx,cy,w,h,label,color,solid,note):
    return {"type":"polygon","label":label,"color":color,"solid":solid,"note":note,
            "points":[[cx*S,cy*S],[(cx+w)*S,cy*S],[(cx+w)*S,(cy+h)*S],[cx*S,(cy+h)*S]]}
for fr in d["frames"]:
    # 去掉之前零散的洞口块，重建一块完整的：gx133..136 × gy50..53
    fr["shapes"]=[s for s in fr["shapes"] if not (s.get("label")=="隧道" and str(s.get("note","")).startswith("v3"))]
    col = "#000000" if fr["id"]=="a5_2026" else "#00000000"
    fr["shapes"].append(poly(133,50,4,4,"隧道",col,True,"v37 mouth east"))
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("east mouth rebuilt 4x4")
