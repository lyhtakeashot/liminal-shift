import io
for name in ["_mdtest\\greybox_check.gd","_mdtest\\scene_bake_check.gd"]:
    t=io.open(name,encoding="utf-8").read().split("\n")
    out=["#### "+name+" (%d lines)"%len(t)]
    for i,l in enumerate(t):
        s=l.strip()
        if s.startswith("func ") or s.startswith("const ") or "FrameData." in l or "HouseShape." in l or "is_free" in l or "standable" in l or "REACH" in l:
            out.append("%d| %s"%(i+1,l.rstrip()))
    io.open(r"lab\_v8_ref_"+name.split("\\")[1]+".txt","w",encoding="utf-8").write("\n".join(out))
