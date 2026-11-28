import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
spec=importlib.util.spec_from_file_location("era","lab/_npc_era.py")
era=importlib.util.module_from_spec(spec); spec.loader.exec_module(era)
def show(tag, im):
    px=im.load(); row=""
    for y in range(6,14):
        s="".join("." if px[x,y][3]==0 else ("L" if (0.299*px[x,y][0]+0.587*px[x,y][1]+0.114*px[x,y][2])>110 else "d") for x in range(0,8))
        row+="y%d:%s "%(y,s)
    print("%-14s %s"%(tag,row))
show("normal", era.build("w2","a1_1926"))
for name in ("ear","male_face","low_collar","deskin","readback","remap","eyes","patch"):
    fn=getattr(era,name,None)
    if fn is None: continue
    era.__dict__[name]=lambda *a,**k: None
    show("no-"+name, era.build("w2","a1_1926"))
    era.__dict__[name]=fn
