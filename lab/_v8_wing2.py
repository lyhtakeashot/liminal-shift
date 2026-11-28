import json
d={h["id"]:h for h in json.load(open(r"_ref\houses\houses_data.json",encoding="utf-8"))}
out=[]
for sid in ["market","school","toyshop","shen_a5","shen_a2","shen_a3","zhou_a4","mill_a1"]:
    h=d[sid]; lot=h["lot"]; w=lot[2]-lot[0]+1; hh=lot[3]-lot[1]+1
    wings=h["wings"]
    x0=min(q[0] for q in wings); y0=min(q[1] for q in wings)
    x1=max(q[0]+q[2] for q in wings); y1=max(q[1]+q[3] for q in wings)
    sw=x1-x0; sh=y1-y0
    sx=12.0/w; sy=7.0/hh
    out.append("%-8s lot=%dx%d wings=%s bbox=%dx%d@(%d,%d) scale=%.3f,%.3f -> pos(%d,%d) size %dx%d  doors=%d gate=%d parts=%d" % (
        sid,w,hh,wings,sw,sh,x0,y0,sx,sy,round(x0*sx),round(y0*sy),round(sw*sx),round(sh*sy),len(h["doors"]),len(h["gate"]),len(h["partitions"])))
open(r"lab\_v8_wing2.txt","w",encoding="utf-8").write("\n".join(out))
