import sys, os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
W,H=src.size; N=W//H
os.makedirs("assets/npc_raw/_ref",exist_ok=True)
Z=8; COLS=9; ROWS=(N+COLS-1)//COLS
sheet=Image.new("RGBA",(COLS*H*Z+(COLS+1)*4, ROWS*H*Z+(ROWS+1)*4),(235,235,235,255))
for i in range(N):
    f=src.crop((i*H,0,(i+1)*H,H)).resize((H*Z,H*Z),Image.NEAREST)
    x=4+(i%COLS)*(H*Z+4); y=4+(i//COLS)*(H*Z+4)
    sheet.alpha_composite(f,(x,y))
sheet.save("assets/npc_raw/_ref/hero_frames_preview.png")
print("frames",N,"preview",sheet.size)
