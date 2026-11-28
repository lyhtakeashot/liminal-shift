import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
spec=importlib.util.spec_from_file_location("era","lab/_npc_era.py")
era=importlib.util.module_from_spec(spec); spec.loader.exec_module(era)
for k,d in era.SPECS.items():
    if k[0]=="w2":
        print(k, "hair=", d.get("hair"))
print()
def lum(p): return 0.299*p[0]+0.587*p[1]+0.114*p[2]
for cid,fid in era.ORDER:
    for name,src in (("disk",f"assets/npc/{cid}_{fid}.png"),):
        im=Image.open(src).convert("RGBA"); px=im.load()
        # 头区 y0..13（32×64 图，头约在 y0..26），统计亮于 120 且不在脸框(x12..20)的像素
        n=0
        for y in range(0,26):
            for x in range(32):
                p=px[x,y]
                if p[3]==0: continue
                if lum(p)>120 and not (13<=x<=19 and 12<=y<=24):
                    n+=1
        print("%-12s light_outside_face=%3d"%(f"{cid}_{fid}",n))
