import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_npc_from_hero.py"
t=open(p,encoding="utf-8").read()
old='            out.putpixel((x, y), (r, gg, b, p[3]))\n    return out\n'
new='            out.putpixel((x, y), (r, gg, b, p[3]))\n    # 引擎约定：贴图默认朝左，facing=="right" 时才水平翻转（world_view._draw_npc）。\n    # 主角帧 9 是朝右的，所以这里统一镜像一次。\n    return out.transpose(Image.FLIP_LEFT_RIGHT)\n'
assert t.count(old)==1, t.count(old)
open(p,"w",encoding="utf-8",newline="\n").write(t.replace(old,new))
print("patched: flip to face left")
