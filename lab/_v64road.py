import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
d=json.load(open(p,encoding="utf-8"))
n=0
for fr in d["frames"]:
    for s in fr["shapes"]:
        if s.get("type")=="rect" and s.get("label")=="路" and s["rect"]==[2672,1600,1648,128]:
            s["rect"]=[2672,1600,1680,128]; n+=1
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("东段路面向前补 1 格:",n,"帧")
