import re
p=r"scripts\world_view.gd"
src=open(p,encoding="utf-8").read().split("\n")
for i,l in enumerate(src):
    if "_player_in_roof_apron" in l or "_player_inside" in l or "FONT_SIZE" in l:
        print(i+1, "|", l)
