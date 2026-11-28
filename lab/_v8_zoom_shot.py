# V8 截图放大裁切（NEAREST，不重渲染：世界是 1:1 像素绘制，放大窗口只扩大视野，不是变焦）。
#   用法： python lab\_v8_zoom_shot.py
#   输入： lab/_shots/v8_bnd_*.png      输出： lab/_shots/zoom_<原名>.png
from PIL import Image
import os

SRC = os.path.join(os.path.dirname(__file__), "_shots")
# 三栋都在这条带里：屏幕 x 690..1110（世界 3954..4374），y 0..720
CROP = (690, 0, 1110, 720)
SCALE = 2

names = sorted(f for f in os.listdir(SRC) if f.startswith("v8_bnd_") and f.endswith(".png"))
for n in names:
    im = Image.open(os.path.join(SRC, n)).convert("RGB")
    box = (CROP[0], CROP[1], min(CROP[2], im.width), min(CROP[3], im.height))
    out = im.crop(box)
    out = out.resize((out.width * SCALE, out.height * SCALE), Image.NEAREST)
    dst = os.path.join(SRC, "zoom_" + n)
    out.save(dst)
    print("ZOOM %s %dx%d -> %dx%d" % (n, box[2] - box[0], box[3] - box[1], out.width, out.height))