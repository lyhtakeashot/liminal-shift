"""临时实验：把 NPC 的基底帧从 9（侧身）换成 0（正面），看脸能不能读出来。

只读 assets/npc/*.png 做对照，产物写到 lab/_shots/_front_vs_side.png，
不碰 assets/。用法：python lab/_npc_front_test.py
"""
import sys, os, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.chdir(ROOT)

spec = importlib.util.spec_from_file_location("npc_era", os.path.join(HERE, "_npc_era.py"))
era = importlib.util.module_from_spec(spec)
spec.loader.exec_module(era)

PICK = [("w1", "a1_1926"), ("w2", "a1_1926"), ("m1", "a2_1951"),
        ("m2", "a2_1951"), ("w3", "a5_2026"), ("m3", "a5_2026")]

# 侧身版（现行）：直接读盘
side = [Image.open("assets/npc/%s_%s.png" % f).convert("RGBA") for f in PICK]

# 正面版：把模块的 FRAME 换成 0 再 build
era.FRAME = 0
front = [era.build(cid, fid) for cid, fid in PICK]

Z, PAD = 8, 10
w = 32 * Z + PAD
h = 64 * Z + PAD
canvas = Image.new("RGB", (w * len(PICK), h * 2 + 30), (58, 74, 58))
for i, im in enumerate(side + front):
    row, col = divmod(i, len(PICK))
    big = im.resize((32 * Z, 64 * Z), Image.NEAREST)
    canvas.paste(big, (col * w, row * h + (30 if row else 0) + 5), big)
canvas.save("lab/_shots/_front_vs_side.png")
print("wrote lab/_shots/_front_vs_side.png", canvas.size)
print("上排=侧身(现行)  下排=正面(实验)")