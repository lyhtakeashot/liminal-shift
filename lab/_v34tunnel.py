import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32; P="data/frames.json"
d=json.load(open(P,encoding="utf-8"))
def poly(cx,cy,w=1,h=1,label="崖",color="#8f8f8f",solid=True,note=""):
    return {"type":"polygon","label":label,"color":color,"solid":solid,"note":note,
            "points":[[cx*S,cy*S],[(cx+w)*S,cy*S],[(cx+w)*S,(cy+h)*S],[cx*S,(cy+h)*S]]}
for fr in d["frames"]:
    shapes=fr["shapes"]
    # 东西两个隧道口：黑格 + 上下各2格岩体护肩
    if fr["id"]=="a5_2026":
        shapes.append(poly(135,50,1,4,"隧道","#000000",True,"v34 mouth east"))
    else:
        shapes.append(poly(135,50,1,4,"隧道","#00000000",True,"v34 mouth east ghost"))
    shapes.append(poly(10,50,1,4,"隧道","#000000",True,"v34 mouth west"))
    for cy in (48,54):
        shapes.append(poly(133,cy,2,2,"崖","#8f8f8f",True,"v34 jamb east"))
        shapes.append(poly(9,cy,2,2,"崖","#8f8f8f",True,"v34 jamb west"))
    print(fr["id"],"shapes",len(shapes))
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("applied")
