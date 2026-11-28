import io
for name in [r"scripts\house_shape.gd", r"scripts\frame_data.gd"]:
    t=io.open(name,encoding="utf-8").read().split("\n")
    out=["#### "+name+" (%d lines)"%len(t)]
    for i,l in enumerate(t):
        s=l.strip()
        if s.startswith("func ") or s.startswith("static func ") or s.startswith("const ") or s.startswith("var "):
            out.append("%d| %s"%(i+1,l.rstrip()))
    io.open(r"lab\_v8_api_"+name.split("\\")[1]+".txt","w",encoding="utf-8").write("\n".join(out))
