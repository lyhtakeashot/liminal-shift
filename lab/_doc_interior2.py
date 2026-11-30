import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="docs/house-spec.md"
s=io.open(p,encoding="utf-8").read()
old="""3. **切时间轴必须在外部完整地图上**：在室内按时间轴 ⇒ 先退回外部地图（落点 = 映射后的同一坐标），再切帧。"""
new="""3. **切帧是在「完整地图」上做的，玩家可以在房屋里切帧**（2026-11-29 二次更正，用户原话：「玩家在房屋里可以切帧，但是切帧的时候，房屋是在完整地图里的」）：室内按时间轴 **不退出室内视图**，玩家留在屋里、位置不动（1:1 映射）；切帧作用于完整地图（房屋是完整地图的一部分），所以**屋里的家具/墙体随年份刷新**，玩家看到的仍是"同一年、同一栋、同一个位置"。
   - 兜底：切到的那一帧里如果**这栋房子不存在**（该地皮上没这栋的 base/wings），强制退回外部地图、落点 = 映射后的同一坐标。"""
assert s.count(old)==1
s=s.replace(old,new)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("ok")
