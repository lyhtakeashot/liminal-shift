from PIL import Image
names=["v1_diorite","v2_granite","v3_tuff","v4_slate"]
sheet=Image.new("RGB",(1024,1024))
for i,n in enumerate(names):
    im=Image.open("lab/_shots/rock_%s.png"%n).convert("RGB")
    sheet.paste(im,((i%2)*512,(i//2)*512))
sheet.save("lab/_shots/_rock_variety.png")
print("preview ok")
