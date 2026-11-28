import sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/camera_rig.gd"
s=open(p,encoding="utf-8").read()
old="""		target = _clamp(target_pos - VIEWPORT * 0.5)"""
new="""		target = _edge_ease(target_pos - VIEWPORT * 0.5)"""
assert old in s
s=s.replace(old,new,1)
helper='''

## 靠近世界边界时的「让位」：越贴近边界，相机跟得越慢，玩家自然偏离画面中心。
## 这样从"玩家居中"过渡到"卡在边界"是渐变的，而不是走到某一点突然停住。
## 返回的是**软夹后**的偏移，仍然不会越出 [0, max_off]（不会露出地图外）。
const EDGE_SOFT := 128.0

func _edge_ease(v: Vector2) -> Vector2:
	var max_off := (world_size - VIEWPORT).max(Vector2.ZERO)
	return Vector2(_ease_axis(v.x, 0.0, max_off.x), _ease_axis(v.y, 0.0, max_off.y))


func _ease_axis(v: float, lo: float, hi: float) -> float:
	if hi <= lo:
		return lo
	var c := clampf(v, lo, hi)
	var dl := c - lo
	var dh := hi - c
	if dl < EDGE_SOFT and dl <= dh:
		var w := 1.0 - dl / EDGE_SOFT
		return lo + dl * (1.0 - 0.5 * w * w * (3.0 - 2.0 * w))
	if dh < EDGE_SOFT:
		var w2 := 1.0 - dh / EDGE_SOFT
		return hi - dh * (1.0 - 0.5 * w2 * w2 * (3.0 - 2.0 * w2))
	return c
'''
s=s.replace("\n\n## 世界边界夹取", helper+"\n\n## 世界边界夹取",1)
open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched camera ease")
