import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
ids=["m1","w1","w2","m2","w3","m3"]
hero=Image.open("美术资产/主角/Sprite-主角-Sheet-64.png").convert("RGBA").crop((0,0,32,64))
sheet=Image.new("RGBA",(7*36,68),(46,44,40,255))
sheet.alpha_composite(hero,(2,2))
for i,cid in enumerate(ids):
    sheet.alpha_composite(Image.open(f"assets/npc/{cid}.png").convert("RGBA"),(38+i*36,2))
sheet.resize((sheet.width*8,sheet.height*8),Image.NEAREST).save("lab/_shots/_hero2_8x.png")
print("ok")
