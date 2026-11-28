from PIL import Image
im=Image.open("lab/_shots/cliff_west.png").convert("RGB")
im.crop((250,150,520,430)).resize((270*4,280*4),Image.NEAREST).save("lab/_shots/_cliff_depth_zoom.png")
print("ok")
