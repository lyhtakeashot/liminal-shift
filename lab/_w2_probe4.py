import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print("HAIR_BLACK =", m.HAIR_BLACK)
for name in ("HAIR_BROWN","HAIR_GREY","HAIR_WHITE"):
    if hasattr(m,name): print(name,"=",getattr(m,name))
print("ramp fn:", m.ramp)
