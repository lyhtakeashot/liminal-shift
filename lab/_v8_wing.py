import json
d={h["id"]:h for h in json.load(open(r"_ref\houses\houses_data.json",encoding="utf-8"))}
out=[]
for sid in ["lu_house","lu_a2","lu_a3","zheng_a4","zhou_house","zhou_a2","zhou_a3","zhou_a4","market_a4","school_a5","toyshop_a5","shen_a1","shen_a2","shen_a3","shen_a4","shen_a5","mill_a1","mill_a2","mill_a3"]:
    if sid not in d: out.append(sid+" MISSING"); continue
    h=d[sid]; lot=h["lot"]; w=lot[2]-lot[0]+1; hh=lot[3]-lot[1]+1
    wings=h["wings"]
    x0=min(w2[0] for w2 in wings); y0=min(w2[1] for w2 in wings)
    x1=max(w2[0]+w2[2] for w2 in wings); y1=max(w2[1]+w2[3] for w2 in wings)
    sw=x1-x0; sh=y1-y0
    sw2=round(sw*12.0/w,2); sh2=round(sh*7.0/hh,2)
    out.append("%-9s lot=%dx%d wing=%dx%d @(%d,%d)  -> in 12x7: %.2fx%.2f (rounded %dx%d)"%(sid,w,hh,sw,sh,x0,y0,sw2,sh2,round(sw2),round(sh2)))
open(r"lab\_v8_wing.txt","w",encoding="utf-8").write("\n".join(out))
