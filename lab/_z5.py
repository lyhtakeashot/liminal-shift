from PIL import Image
im=Image.open("lab/_shots/cliff_south.png").convert("RGB")
im.crop((380,520,700,620)).resize((320*4,100*4),Image.NEAREST).save("lab/_shots/_south_edge_zoom.png")
print("ok")
