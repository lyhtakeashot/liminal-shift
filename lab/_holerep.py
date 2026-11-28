import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    cells=set()
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        xs=[p[0] for p in s["points"]]; ys=[p[1] for p in s["points"]]
        for gx in range(int(min(xs)//S),int(max(xs)//S)):
            for gy in range(int(min(ys)//S),int(max(ys)//S)):
                cells.add((gx,gy))
    # 洞检测：南带围成的区域内是否有空
    holes=[(gx,gy) for gx in range(0,150) for gy in range(12,110) if (gx,gy) not in cells and ((gx<=12) or (gx>=136) or (gy>=90))]
    print(fr["id"],"cliff cells",len(cells),"holes",len(holes),holes[:8])
