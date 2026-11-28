from PIL import Image
im=Image.open("lab/_shots/plan_a1_1926.png")
# 裁主路一带：世界格 x0..140 / y40..56 → 像素换算同 _map_plan.py
S,SC,OX,OY=32,0.42,96,86
box=(OX+0*S*SC, OY+40*S*SC, OX+140*S*SC, OY+56*S*SC)
im.crop([int(v) for v in box]).resize((int((box[2]-box[0])*2), int((box[3]-box[1])*2)), Image.NEAREST).save("lab/_shots/road_a1_strip.png")
box2=(OX+0*S*SC, OY+40*S*SC, OX+140*S*SC, OY+56*S*SC)
im2=Image.open("lab/_shots/plan_a2_1951.png")
im2.crop([int(v) for v in box2]).resize((int((box2[2]-box2[0])*2), int((box2[3]-box2[1])*2)), Image.NEAREST).save("lab/_shots/road_a2_strip.png")
print("ok")
