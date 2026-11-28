import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def poly(cx,cy,w,h,label,color,solid,note):
    return {"type":"polygon","label":label,"color":color,"solid":solid,"note":note,
            "points":[[cx*S,cy*S],[(cx+w)*S,cy*S],[(cx+w)*S,(cy+h)*S],[cx*S,(cy+h)*S]]}
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if not str(s.get("note","")).startswith("v38")]
    col="#" if False else None
    ecol = "#000000" if fr["id"]=="a5_2026" else "#00000000"
    fr["shapes"].append(poly(136,50,1,4,"隧道",ecol,True,"v39 mouth east"))
    fr["shapes"].append(poly(9,50,1,4,"隧道","#000000",True,"v39 mouth west"))
    for cy in (48,54):
        fr["shapes"].append(poly(133,cy,2,2,"崖","#8f8f8f",True,"v39 jamb east"))
        fr["shapes"].append(poly(10,cy,2,2,"崖","#8f8f8f",True,"v39 jamb west"))
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("west mouth mirrored: black gx9, jamb gx10-11")
