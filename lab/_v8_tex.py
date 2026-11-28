import os
base=r"assets\village\houses"
out=[]
need=[("zhou","a1"),("zhou","a2"),("zhou","a3"),("zhou","a4"),("zheng","a4"),("lu","a1"),("lu","a2"),("lu","a3"),("shen","a1"),("shen","a2"),("shen","a3"),("market","a4"),("school","a5"),("toyshop","a5")]
for fam,fr in need:
    row=[]
    for k in ("base","roof"):
        p=os.path.join(base,fam,"%s_%s.png"%(fr,k))
        row.append(("OK " if os.path.exists(p) else "MISS")+" "+p)
    out.append(" | ".join(row))
out.append("---- 全部目录 ----")
for fam in sorted(os.listdir(base)):
    d=os.path.join(base,fam)
    if os.path.isdir(d):
        out.append(fam+": "+", ".join(sorted(f for f in os.listdir(d) if f.endswith(".png"))))
open(r"lab\_v8_tex.txt","w",encoding="utf-8").write("\n".join(out))
