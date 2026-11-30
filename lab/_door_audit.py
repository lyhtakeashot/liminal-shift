import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
print("entries",len(d),"keys",sorted(d[0].keys()))
for h in d:
    hid=h.get("id") or h.get("house") or "?"
    doors=[tuple(x) for x in h.get("doors",[])]
    demo=[tuple(x) for x in h.get("demolished",[])]
    inter=sorted(set(doors)&set(demo))
    furn=h.get("furniture",[])
    clash=[]
    for f in furn:
        r=f.get("rect")
        if not r: continue
        fx,fy,fw,fh=r[0],r[1],r[2],r[3]
        for (dx,dy) in doors:
            if fx<=dx<fx+fw and fy<=dy<fy+fh:
                clash.append((f.get("name"),(dx,dy)))
    if inter or clash:
        print(f"[{hid}] doors={doors} D∩拆墙={inter} 家具正压门={clash}")
