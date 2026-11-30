from PIL import Image
im=Image.open("lab/_shots/interior_dark_inside.png").convert("RGB")
im.crop((345,55,560,265)).resize((215*5,210*5),Image.NEAREST).save("lab/_shots/_ticks_zoom.png")
print("ok")
