import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def poly(cx,cy,w,h,label,color,solid,note):
    return {"type":"polygon","label":label,"color":color,"solid":solid,"note":note,
            "points":[[cx*S,cy*S],[(cx+w)*S,cy*S],[(cx+w)*S,(cy+h)*S],[cx*S,(cy+h)*S]]}
for fr in d["frames"]:
    fr["shapes"].append(poly(135,48,1,2,"崖","#8f8f8f",True,"v35 east lip N"))
    fr["shapes"].append(poly(135,54,1,2,"崖","#8f8f8f",True,"v35 east lip S"))
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("added east lips")
