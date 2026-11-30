import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
def grid(h):
    lot=h["lot"]; x0,y0,w,hh=lot[0],lot[1],lot[2],lot[3]
    interior=set()
    for wg in h["wings"]:
        wx,wy,ww,wh=wg[0],wg[1],wg[2],wg[3]
        for j in range(wy+1,wy+wh-1):
            for i in range(wx+1,wx+ww-1):
                interior.add((i,j))
    doors={(x[0],x[1]) for x in h.get("doors",[])}
    gate={(x[0],x[1]) for x in h.get("gate",[])}
    part=set()
    for p in h.get("partitions",[]):
        if p[0]==p[2]:
            for j in range(min(p[1],p[3]),max(p[1],p[3])+1): part.add((p[0],j))
        else:
            for i in range(min(p[0],p[2]),max(p[0],p[2])+1): part.add((i,p[1]))
    demo={(x[0],x[1]) for x in h.get("demolished",[])}
    rows=[]
    for j in range(y0,y0+hh):
        r=""
        for i in range(x0,x0+w):
            c=(i,j)
            nb=[(i+1,j),(i-1,j),(i,j+1),(i,j-1)]
            isw=any((n in interior) for n in nb) and c not in interior
            if c in gate: r+="G"
            elif c in doors: r+="D"
            elif c in part or isw: r+="#" if c not in demo else "x"
            elif c in interior: r+="."
            else: r+=" "
        rows.append(r)
    return rows,doors,demo,part
for hid in ("mill_a2","mill_a3","lu_a2","lu_a3"):
    h=next(x for x in d if x["id"]==hid)
    rows,doors,demo,part=grid(h)
    print(f"===== {hid}  doors={sorted(doors)} demolished={sorted(demo)}  (x=拆墙残垣)")
    for i,r in enumerate(rows): print(f"{i:2d} {r}")
