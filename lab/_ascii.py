import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
sheet=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=sheet.crop((9*32,0,10*32,32))
G={
 "H":[(75,52,21),(92,69,42),(112,76,49),(139,114,83),(176,150,119),(203,184,143),(225,208,172)],   # hair browns
 "S":[(170,113,98),(185,101,91),(243,165,143),(255,200,155),(255,237,206)],                      # skin
 "E":[(76,1,15),(104,20,52),(215,124,164)],                                                      # eyes
 "K":[(61,61,61),(75,75,75)],                                                                    # dark cloth
 "C":[(102,102,102),(129,129,129),(154,154,154),(180,180,180),(205,205,203),(247,247,237)],       # light cloth
 "G":[(190,138,3),(221,165,62),(251,231,118),(255,225,165)],                                     # gold
 "O":[(6,15,6),(47,36,22)],                                                                      # outline
}
idx={}
for k,v in G.items():
    for i,c in enumerate(v): idx[c+(255,)]=(k,i)
rows=[]
for y in range(32):
    line=""
    for x in range(32):
        p=f.getpixel((x,y))
        if p[3]==0: line+=". "
        else:
            g=idx.get(p)
            line+= (g[0] if g else "?")+" "
    rows.append(line)
print("    "+"".join(str(x%10)+" " for x in range(32)))
for y,l in enumerate(rows):
    print("%2d  %s"%(y,l))
