import sys,glob,os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
files=sorted(glob.glob("lab/_sdvref/b*.jpg"))
CW,CH=320,200
cols=5; rows=(len(files)+cols-1)//cols
sheet=Image.new("RGB",(CW*cols,(CH+18)*rows),(24,24,24))
d=ImageDraw.Draw(sheet)
for i,f in enumerate(files):
    im=Image.open(f).convert("RGB")
    im.thumbnail((CW,CH))
    x=(i%cols)*CW; y=(i//cols)*(CH+18)
    sheet.paste(im,(x,y+18))
    d.text((x+4,y+3),os.path.basename(f),(255,220,120))
sheet.save("lab/_shots/_sdvref_sheet.png")
print("sheet",sheet.size,len(files))
