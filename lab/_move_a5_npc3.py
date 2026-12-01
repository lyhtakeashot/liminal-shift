import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/npc.json"; raw=open(p,encoding="utf-8").read(); d=json.loads(raw)
for e in d["npcs"]:
    if e["frame"]=="a5_2026":
        if e["id"]=="m3": e["pos"]=[2240,1920]; e["facing"]="right"
        if e["id"]=="w3": e["pos"]=[2464,1920]; e["facing"]="left"
open(p,"w",encoding="utf-8",newline="").write(json.dumps(d,ensure_ascii=False,indent=2)+("\n" if raw.endswith("\n") else ""))

q="data/frames.json"; r2=open(q,encoding="utf-8").read(); fr=json.loads(r2)
for f in fr["frames"]:
    if f["id"]=="a5_2026":
        for z in f.get("hearsay",[]) or []:
            if z.get("scene")=="a5_road":
                z["at"]=[2352,1920]; z["radius"]=112
open(q,"w",encoding="utf-8",newline="").write(json.dumps(fr,ensure_ascii=False,indent=2)+("\n" if r2.endswith("\n") else ""))
print("ok")
