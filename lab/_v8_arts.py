import os,json
from PIL import Image
R=r"D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift"
base=os.path.join(R,"assets","village","houses")
for fam in sorted(os.listdir(base)):
    d=os.path.join(base,fam)
    if not os.path.isdir(d): continue
    items=[]
    for f in sorted(os.listdir(d)):
        if f.endswith("_base.png") or f.endswith("_roof.png"):
            try: sz=Image.open(os.path.join(d,f)).size
            except Exception as e: sz=str(e)
            items.append("%s %s"%(f,sz))
    print(fam+": "+" | ".join(items))
print()
# FAMILY 表
txt=open(os.path.join(R,"scripts","world_view.gd"),encoding="utf-8").read().split("\n")
s=[i for i,l in enumerate(txt) if "const FAMILY" in l][0]
print("FAMILY at line",s+1)
for l in txt[s:s+40]:
    print(l)
