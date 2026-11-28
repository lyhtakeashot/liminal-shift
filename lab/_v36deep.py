import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def poly(cx,cy,w,h,label,color,solid,note):
    return {"type":"polygon","label":label,"color":color,"solid":solid,"note":note,
            "points":[[cx*S,cy*S],[(cx+w)*S,cy*S],[(cx+w)*S,(cy+h)*S],[cx*S,(cy+h)*S]]}
for fr in d["frames"]:
    # 东侧路面延伸到洞口（x 到 4320 = gx135）
    for s in fr["shapes"]:
        if s.get("road") and "rect" in s:
            x,y,w,h=s["rect"]
            if abs(x-2672)<2 and y==1600:
                s["rect"]=[x,y,4320-x,h]
                print(fr["id"],"road extended ->",s["rect"])
    # 洞口加深一格：黑块覆盖 gx135..136
    col = "#000000" if fr["id"]=="a5_2026" else "#00000000"
    fr["shapes"].append(poly(136,50,1,4,"隧道",col,True,"v36 mouth east deep"))
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ok")
