import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for f in ["road_a1_tiles","road_a4_tiles","road_a5_tiles","ground_a5_tiles_l8"]:
    im = Image.open(f"assets/village/scene/{f}.png").convert("RGB")
    print(f, im.size, "colors", len(set(im.getdata())))
    small = im.resize((im.width*3, im.height*3), Image.NEAREST) if im.width<=96 else im
    small.save(f"lab/_shots/_tile_{f}.png")
    # edge symmetry
    w,h = im.size
    px = im.load()
    print("  edgeLR_equal", all(px[0,y]==px[w-1,y] for y in range(h)))
