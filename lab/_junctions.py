import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8")); S=32
def cells(fr):
    R=set()
    for s in fr["shapes"]:
        if "路" not in str(s.get("label","")): continue
        if s.get("type")=="rect":
            r=s["rect"]
            x0=r[0]//S; y0=r[1]//S
            x1=(r[0]+max(r[2],32))//S; y1=(r[1]+max(r[3],32))//S
            for y in range(y0,y1+1):
                for x in range(x0,x1+1): R.add((x,y))
    return R
for fid in ("a1_1926","a2_1951"):
    fr=[f for f in d["frames"] if f["id"]==fid][0]
    R=cells(fr)
    # 主路行：统计每行的格数，取最多的连续 2 行
    from collections import Counter
    rowc=Counter(y for x,y in R)
    main_rows=sorted([y for y,c in rowc.items() if c>50])
    print(fid,"主路行:",main_rows)
    if not main_rows: continue
    band=set(main_rows)
    # 分支列：主路行上下有路的列
    branch=sorted({x for (x,y) in R if y not in band and any((x,yy) in R for yy in band)})
    xs=sorted(x for x,y in R if y in band)
    print("  主路横向范围:",xs[0],"..",xs[-1])
    print("  分支列:",branch)
