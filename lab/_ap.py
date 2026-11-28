import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_npc_ai.py"
t=open(p,encoding="utf-8-sig").read()
t=t.replace("    canvas.alpha_composite(im, ((SIZE - im.width) // 2, SIZE - im.height))\n    return outline(posterize(boost(canvas), colors))",
"""    canvas.alpha_composite(im, ((SIZE - im.width) // 2, SIZE - im.height))
    out = outline(posterize(boost(canvas), colors))
    # 引擎约定：贴图默认朝左，facing=="right" 时才翻转（world_view._draw_npc）。
    # 参考帧是朝右的，所以统一镜像一次。
    return out.transpose(Image.FLIP_LEFT_RIGHT)""")
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched flip")
