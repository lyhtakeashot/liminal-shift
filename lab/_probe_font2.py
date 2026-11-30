import sys
sys.path.insert(0,"lab")
from PIL import Image
im=Image.open("assets/ui/mapbig_a1_1926.png").convert("RGB")
W,H=im.size
# 老井 at world (2368,832) -> out (592,208); label to the right
reg=im.crop((592-6,208-12,592+80,208+16))
cols={}
for px in reg.getdata(): cols[px]=cols.get(px,0)+1
print("region distinct colors:",len(cols))
print("sample non-base:",[k for k in sorted(cols,key=lambda k:-cols[k])[:6]])
# count pixels that are "light" (text ink blends toward 207,196,168)
light=[px for px in im.getdata() if px[0]>150 and px[1]>140 and px[2]>120]
print("light-ish px:",len(light))
