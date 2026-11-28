from PIL import Image
im=Image.open("lab/_shots/_diag_magenta.png").convert("RGB")
y=300
for x in range(300,346,4):
    print(x, im.getpixel((x,y)))
