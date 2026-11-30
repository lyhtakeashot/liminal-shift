import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC="assets/art_raw/cover_a.png"
FONT="assets/fonts/NotoSansSC-VF.ttf"
base=Image.open(SRC).convert("RGB")
W,H=base.size
print("src",W,H)

def font(sz,wght=700):
    f=ImageFont.truetype(FONT,sz)
    try: f.set_variation_by_axes([wght])
    except Exception as e: print("warn",e)
    return f

def shade(im, frac=0.32, top=True):
    ov=Image.new("L",im.size,0)
    d=ImageDraw.Draw(ov)
    h=int(im.size[1]*frac)
    for y in range(h):
        a=int(150*(1-y/h)**1.3)
        d.line([(0,y),(im.size[0],y)],fill=a)
    dark=Image.new("RGB",im.size,(8,10,14))
    return Image.composite(dark,im,ov)

def draw_center(im,title="SHIFT",sub="阈限迁移",y=90,tsz=170,ssz=54,gap=8):
    im=im.copy(); d=ImageDraw.Draw(im)
    ft=font(tsz,800); fs=font(ssz,500)
    tw=d.textlength(title,font=ft)
    # letter spacing
    sp=18
    total=tw+sp*(len(title)-1)
    x=(W-total)/2
    for ch in title:
        d.text((x,y),ch,font=ft,fill=(240,235,226))
        x+=d.textlength(ch,font=ft)+sp
    sw=d.textlength(sub,font=fs)
    d.text(((W-sw)/2,y+tsz+gap+14),sub,font=fs,fill=(214,206,192))
    return im

def draw_corner(im,title="SHIFT",sub="阈限迁移"):
    im=im.copy(); d=ImageDraw.Draw(im)
    ft=font(120,800); fs=font(40,500)
    d.text((70,H-260),title,font=ft,fill=(242,238,230))
    d.text((74,H-260+140),sub,font=fs,fill=(206,198,184))
    return im

v1=draw_center(shade(base,0.30))
v2=draw_corner(base)
v3=base
for name,im in (("cover_t1_center",v1),("cover_t2_corner",v2),("cover_t3_plain",v3)):
    im.save(f"assets/art_raw/{name}_1260.png")
    im.resize((630,500),Image.LANCZOS).save(f"assets/art_raw/{name}_630.png")
    print("ok",name)
