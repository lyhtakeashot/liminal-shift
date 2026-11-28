import json,io,sys,os,re
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(io.open("data/frames.json",encoding="utf-8"))
hd=json.load(io.open("_ref/houses/houses_data.json",encoding="utf-8"))
byname={h["id"]:h.get("name","") for h in hd}
print("frames:", [f.get("id") for f in fr["frames"]])
for f in fr["frames"]:
    sids=[]
    def walk(o):
        if isinstance(o,dict):
            for k,v in o.items():
                if k=="sid" and isinstance(v,str): sids.append(v)
                else: walk(v)
        elif isinstance(o,list):
            for v in o: walk(v)
    walk(f)
    seen=[]
    for s in sids:
        if s not in seen: seen.append(s)
    print("\n==",f.get("id"),"houses:",len(seen))
    for s in seen:
        print("   ",s,"|",byname.get(s,"?")[:40])
