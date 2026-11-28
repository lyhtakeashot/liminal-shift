import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
SKIN=[(225,162,143),(238,193,156),(242,227,201),(213,200,170)]
def near(p):
    return min((p[0]-c[0])**2+(p[1]-c[1])**2+(p[2]-c[2])**2 for c in SKIN) <= 26**2
for f in ("w1_a1_1926","w2_a1_1926","w3_a5_2026","m1_a2_1951","m2_a4_2001","m3_a5_2026"):
    im=Image.open(f"assets/npc/{f}.png").convert("RGBA"); px=im.load()
    xs=[x for y in range(13,26) for x in range(im.width) if px[x,y][3]>0 and near(px[x,y][:3])]
    print(f, "face_x_range=", (min(xs),max(xs)) if xs else None)
