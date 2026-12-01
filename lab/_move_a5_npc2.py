import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/npc.json"; raw=open(p,encoding="utf-8").read(); d=json.loads(raw)
for e in d["npcs"]:
    if e["frame"]=="a5_2026":
        if e["id"]=="m3": e["pos"]=[2240,1536]; e["facing"]="right"
        if e["id"]=="w3": e["pos"]=[2304,1504]; e["facing"]="left"
out=json.dumps(d,ensure_ascii=False,indent=2)+("\n" if raw.endswith("\n") else "")
open(p,"w",encoding="utf-8",newline="").write(out)

q="data/frames.json"; raw2=open(q,encoding="utf-8").read(); fr=json.loads(raw2)
same=json.dumps(fr,ensure_ascii=False,indent=2)+("\n" if raw2.endswith("\n") else "")==raw2
print("frames roundtrip_same",same)
n=0
for f in fr["frames"]:
    if f["id"]=="a5_2026":
        for z in f.get("hearsay",[]) or []:
            if z.get("scene")=="a5_road" and z.get("radius")!=160:
                z["radius"]=160; n+=1
print("zones touched",n)
out2=json.dumps(fr,ensure_ascii=False,indent=2)+("\n" if raw2.endswith("\n") else "")
open(q,"w",encoding="utf-8",newline="").write(out2)
print("done")
