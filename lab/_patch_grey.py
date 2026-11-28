import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"
s=io.open(p,encoding="utf-8").read()

# 1) remap 增加 ymax
old1="def remap(im, cols, rp, ymin=0):"
new1="def remap(im, cols, rp, ymin=0, ymax=None):"
assert s.count(old1)==1
s=s.replace(old1,new1)
old2="    for y in range(ymin, S):"
new2="    for y in range(ymin, S if ymax is None else min(ymax, S)):"
assert s.count(old2)>=1
s=s.replace(old2,new2,1)

# 2) 头部中性灰发色表
old3="SKIN_HI = [(213, 200, 170), (236, 236, 227), (242, 227, 201)]   # 脸部高光（原画 W 区）"
new3=("SKIN_HI = [(213, 200, 170), (236, 236, 227), (242, 227, 201)]   # 脸部高光（原画 W 区）\n"
      "# 原画头发其实有**两个色系**：暖褐（HAIR）和中性的灰（下面这组）。HAIR 里只有褐色，\n"
      "# 灰发像素一直原样漏过去 —— 这就是 w2 脑袋上"一块灰"的来源（用户：头发凸起一块）。\n"
      "# 只在头部行（y<14）把灰发并进发色阶，不然会把 m2 的灰长衫一起染掉。\n"
      "HAIR_NEUTRAL = [(61, 61, 60), (74, 74, 74), (100, 100, 99), (125, 125, 124),\n"
      "                (149, 149, 148), (197, 197, 194)]")
assert s.count(old3)==1
s=s.replace(old3,new3)

# 3) build 里在发色处理之后补一刀
old4="""    if d.get(\"short_hair\"):
        short_hair(im, hair_mask, cloth, cut_y=d.get(\"cut_y\", 13))"""
new4="""    # 灰发并入发色阶（只动头部行）
    remap(im, set(HAIR_NEUTRAL), ramp(*d[\"hair\"]), ymax=14)
    if d.get(\"short_hair\"):
        short_hair(im, hair_mask, cloth, cut_y=d.get(\"cut_y\", 13))"""
assert s.count(old4)==1
s=s.replace(old4,new4)
io.open(p,"w",encoding="utf-8").write(s)
print("patched ok")
