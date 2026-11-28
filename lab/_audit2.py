import sys, json
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))
for f in fr["frames"]:
    h=f.get("hearsay")
    if not h: continue
    zs=h if isinstance(h,list) else h.get("zones",[])
    for z in zs:
        print(f["id"], {k:(v if k!="lines" else f"<{len(v)}>") for k,v in z.items()})
    break
print("---- 首行抽样，对 docs/npc.md ----")
for f in fr["frames"]:
    h=f.get("hearsay")
    if not h: continue
    zs=h if isinstance(h,list) else h.get("zones",[])
    for z in zs:
        print(f["id"], "|", z["lines"][0])
