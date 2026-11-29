import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC="assets/art_raw/cover_a.png"; FONT="assets/fonts/NotoSansSC-VF.ttf"
im=Image.open(SRC).convert("RGB"); W,H=im.size

def f(sz,w):
    ft=ImageFont.truetype(FONT,sz); ft.set_variation_by_axes([w]); return ft

# 顶部压暗，给标题留出可读的背景（很轻，不破坏画面）
ov=Image.new("L",im.size,0); d=ImageDraw.Draw(ov)
hh=int(H*0.36)
for y in range(hh):
    d.line([(0,y),(W,y)],fill=int(120*(1-y/hh)**1.6))
im=Image.composite(Image.new("RGB",im.size,(10,12,16)),im,ov)

title,sub="SHIFT","阈限迁移"
ft,fs=f(178,800),f(52,600)
sp=22
widths=[d2 for d2 in [ImageDraw.Draw(im).textlength(c,font=ft) for c in title]]
total=sum(widths)+sp*(len(title)-1)
x=(W-total)/2; y=72

def layer_text(draw,text,font,x,y,fill,spacing,shadow):
    cx=x
    for ch in text:
        draw.text((cx+shadow,y+shadow),ch,font=font,fill=(0,0,0,120))
        draw.text((cx,y),ch,font=font,fill=fill)
        cx+=draw.textlength(ch,font=font)+spacing

# 阴影层（单独模糊后合成，避免描边脏）
sh=Image.new("RGBA",im.size,(0,0,0,0)); ds=ImageDraw.Draw(sh)
layer_text(ds,title,ft,x,y,(0,0,0,255),sp,6)
sw=ds.textlength(sub,font=fs)
ds.text((((W-sw)/2)+4, y+178+10+26), sub, font=fs, fill=(0,0,0,255))
sh=sh.filter(ImageFilter.GaussianBlur(9))
im=Image.alpha_composite(im.convert("RGBA"),sh).convert("RGB")

d=ImageDraw.Draw(im)
layer_text(d,title,ft,x,y,(241,236,227),sp,0)
d.text(((W-sw)/2, y+178+10+26), sub, font=fs, fill=(219,210,194))

im.save("assets/art_raw/cover_final_1260.png")
im.resize((630,500),Image.LANCZOS).save("assets/art_raw/cover_final_630.png")
print("ok")
