import sys, json, math
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))
np=json.load(open("data/npc.json",encoding="utf-8"))
npc_by={}
for e in np.get("npcs",np if isinstance(np,list) else []):
    npc_by.setdefault(e["frame"],[]).append(e)
print("frames with hearsay:")
for f in fr["frames"]:
    h=f.get("hearsay")
    if not h: continue
    zs=h if isinstance(h,list) else h.get("zones",[])
    names=[e["id"] for e in npc_by.get(f["id"],[])]
    print(f" {f['id']:10s} zones={len(zs)} npcs={names}")
    for z in zs:
        at=z.get("at"); r=z.get("r")
        ds=[(e["id"], round(math.dist(at,e["pos"]))) for e in npc_by.get(f["id"],[])]
        print(f"    at={at} r={r} lines={len(z.get('lines',[]))} dist={ds}")
