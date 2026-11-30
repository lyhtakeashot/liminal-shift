import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))
npcs=json.load(open("data/npc.json",encoding="utf-8"))
by_frame={}
lst = npcs["npcs"] if isinstance(npcs,dict) else npcs
for n in lst: by_frame.setdefault(n["frame"],[]).append(n)
for f in fr["frames"]:
    fid=f["id"]
    zs=f.get("hearsay",[]) or []
    print(f"== {fid}  NPC={[n['id'] for n in by_frame.get(fid,[])]}  zones={len(zs)}")
    for z in zs:
        at=z.get("at"); r=z.get("radius")
        near=[]
        for n in by_frame.get(fid,[]):
            d=math.hypot(n["pos"][0]-at[0], n["pos"][1]-at[1])
            if d<=r+200: near.append((n["id"],round(d/32,1)))
        lines=z.get("lines",[])
        print(f"   zone at={at} r={r} lines={len(lines)} near={near}")
        for i,l in enumerate(lines):
            print(f"      [{i}] {l[:28]}")
