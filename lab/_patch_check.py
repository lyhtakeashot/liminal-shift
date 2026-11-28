import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
spec=importlib.util.spec_from_file_location("era","lab/_npc_era.py")
era=importlib.util.module_from_spec(spec); spec.loader.exec_module(era)
SK=era.SKIN_ALL
def near(p):
    return min((p[0]-c[0])**2+(p[1]-c[1])**2+(p[2]-c[2])**2 for c in SK) <= 34*34
bad_total=0
for cid,fid in era.ORDER:
    im=Image.open(f"assets/npc/{cid}_{fid}.png").convert("RGBA"); px=im.load()
    n=0
    for y in range(0,26):
        for x in range(32):
            p=px[x,y]
            if p[3]==0: continue
            if near(p[:3]) and not (15<=y<=25 and x<=13): n+=1
    bad_total+=n
    print("%-12s stray_skin_in_head=%d"%(f"{cid}_{fid}",n))
print("TOTAL",bad_total)
# 出图
ids=[f"{c}_{f}" for c,f in era.ORDER]
Z=8; W=32*Z; H=64*Z
canvas=Image.new("RGB",(W*6, H*2),(58,74,58))
for i,name in enumerate(ids):
    im=Image.open(f"assets/npc/{name}.png").convert("RGBA").resize((W,H),Image.NEAREST)
    canvas.paste(im,((i%6)*W,(i//6)*H),im)
canvas.save("lab/_shots/_n4_sheet2.png")
print("sheet ok")
