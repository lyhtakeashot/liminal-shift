import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/timeline.gd"
s=io.open(p,encoding="utf-8").read()
old="""		for rect in ld["rects"]:
			if (rect as Rect2).intersects(probe):
				return false"""
new="""		for rect in ld["rects"]:
			# 家具矩形向内收 4px：否则 32px 行距 - 28px 人身 => 走道只剩 4px，教室几乎无法通行。
			# 收缩后走道 12px，仍不可能穿过家具中心。
			if (rect as Rect2).grow(-FURN_INSET).intersects(probe):
				return false"""
assert s.count(old)==1
s=s.replace(old,new)
anchor="func furniture_free"
i=s.find(anchor)
s=s[:i]+"## 家具碰撞矩形向内收缩量（像素）。见 furniture_free() 里的注释。\nconst FURN_INSET := 4.0\n\n\n"+s[i:]
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched", s.count("FURN_INSET"))
