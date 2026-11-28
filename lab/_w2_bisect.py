import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
spec=importlib.util.spec_from_file_location("era","lab/_npc_era.py")
era=importlib.util.module_from_spec(spec); spec.loader.exec_module(era)
def show(tag, im):
    px=im.load()
    row=""
    for y in range(6,14):
        s=""
        for x in range(0,8):
            p=px[x,y]
            s += "." if p[3]==0 else ("L" if (0.299*p[0]+0.587*p[1]+0.114*p[2])>110 else "d")
        row += "y%d:%s "%(y,s)
    print(tag,row)
show("normal ", era.build("w2","a1_1926"))
for name in ("headscarf","bun","strawhat","beard"):
    fn=getattr(era,name,None)
    if fn is None: continue
    era.__dict__[name]=lambda *a, **k: None
    show("no-%-9s"%name, era.build("w2","a1_1926"))
    era.__dict__[name]=fn
