import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="docs/house-spec.md"
s=io.open(p,encoding="utf-8").read()
old="""   - 兜底：切到的那一帧里如果**这栋房子不存在**（该地皮上没这栋的 base/wings），强制退回外部地图、落点 = 映射后的同一坐标。"""
new="""   - **不需要任何「房子不存在」的特判**：内外映射只是空间坐标的加减关系（玩家坐标原样保留，不做变换）。室内视图的成立条件就是「当前帧这一栋存在 **且** 玩家站在它的占地内」；房子在这一帧不存在 ⇒ 条件不成立 ⇒ 自动就是外部视图，人就在那个坐标上站着。"""
assert s.count(old)==1
s=s.replace(old,new)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("ok")
