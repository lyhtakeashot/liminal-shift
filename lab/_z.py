from PIL import Image
im=Image.open("lab/_shots/_diag_magenta.png").convert("RGB")
box=(250,150,420,420)
im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.NEAREST).save("lab/_shots/_diag_zoom.png")
print("ok")
