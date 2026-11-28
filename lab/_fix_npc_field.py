import json,sys
sys.stdout.reconfigure(encoding="utf-8")
np=json.load(open("data/npc.json",encoding="utf-8"))
items = np if isinstance(np,list) else np.get("npcs")
n=0
for e in items:
    if e.get("frame") in ("a2_1951","a3_1976") and e.get("id") in ("m1","m2","w1","w2"):
        p=e.get("pos");
        if p[0]==4352: e["pos"]=[4160,p[1]]; n+=1
json.dump(np,open("data/npc.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("npc moved",n)
d=json.load(open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    for z in f.get("hearsay",[]):
        if z.get("scene") in ("a2_field","a3_field") and z.get("at")==[4352,512]:
            z["at"]=[4160,512]; print("zone moved",f["id"],z["scene"])
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
