import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def poly(cx,cy,w,h,label,color,solid,note):
    return {"type":"polygon","label":label,"color":color,"solid":solid,"note":note,
            "points":[[cx*S,cy*S],[(cx+w)*S,cy*S],[(cx+w)*S,(cy+h)*S],[cx*S,(cy+h)*S]]}
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if not str(s.get("note","")).startswith("v41 jamb")]
    for cy in (48,54):
        # east mouth face = gx136 -> shoulders occupy 134..135 (protrude exactly 2)
        fr["shapes"].append(poly(134,cy,2,2,"崖","#8f8f8f",True,"v41 jamb east d2"))
        # west mouth face = gx9 -> shoulders occupy 10..11 (protrude exactly 2)
        fr["shapes"].append(poly(10,cy,2,2,"崖","#8f8f8f",True,"v41 jamb west d2"))
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("shoulders set to exactly 2 cells protrusion")
