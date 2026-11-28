import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
# 左：星露谷原始截图里那块崖面（6× 放大，看得到源像素有多糊）
src=Image.open("lab/_sdvref/b00.jpg").convert("RGB").crop((96,336,208,480))
L=src.resize((src.width*6,src.height*6),Image.NEAREST)
# 右：游戏里铺上去的效果（2× 放大）
g=Image.open("lab/_shots/cliff_south.png").convert("RGB").crop((96,556,464,720))
R=g.resize((g.width*2,g.height*2),Image.NEAREST)
W=L.width+R.width+30; H=max(L.height,R.height)+34
sheet=Image.new("RGB",(W,H),(18,18,18))
d=ImageDraw.Draw(sheet)
d.text((6,8),"SDV source screenshot crop x6 (800x500 JPEG -> already blurred)",(255,220,120))
d.text((L.width+24,8),"in-game, our cliff band x2",(255,220,120))
sheet.paste(L,(0,30)); sheet.paste(R,(L.width+30,30))
sheet.save("lab/_shots/_sdv_vs_ingame.png")
print(sheet.size)
# 源截图原始 1:1 尺寸也放大一份，看清真实信息量
src.save("lab/_shots/_sdv_src_1to1.png")
