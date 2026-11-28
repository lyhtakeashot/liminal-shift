from PIL import Image
names=["diorite","granite","tuff","slate"]
tiles=[Image.open("lab/_shots/rock_%s.png"%n).convert("RGB") for n in names]
W=512*2; H=512*2
sheet=Image.new("RGB",(W,H))
order=[[0,1],[3,2]]
for y in range(2):
    for x in range(2):
        sheet.paste(tiles[order[y][x]],(x*512,y*512))
sheet.save("lab/_shots/_rock_variety.png")
print("ok")
