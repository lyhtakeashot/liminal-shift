extends SceneTree

## 老槐贴图接线专项自检（PROMPT-tree-prop-exec.md 的 T1/T2/T3）
##
##   1. T1：a4/a5 两帧的「槐」命中真贴图 —— `_prop_tex` 非 null、`_prop_box_tex` 宽 =
##      直径、**高 = 原生贴图高**（3/4 视角图非正方）、1:1 不缩放，且**树干底边（贴图
##      最后一行）压在环岛圆心 center.y**、冠面往北展开（2026-12-01 锚点改动）
##   2. T2：a5 的 w3/m3 不被树冠盖住（不在树冠盒里，或脚底 y 在树干线以南 ⇒ 画在树前面），
##      旁听 zone 的 at = 两 NPC 中点（H9，≤8px），facing 与改动前一致
##   3. T3：a4 的槐也走贴图（不是色块）
##   4. 回归：槐是 solid:false（只改画不改走）；a1–a3 的槐仍然命中贴图；a4/a5 没有顺带
##      把河/路/田/井 也接上（仍是色块降级，与 docs/ART-GAP-A4A5 的口径一致）

const WorldView = preload("res://scripts/world_view.gd")
const AssetDraw = preload("res://scripts/asset_draw.gd")

const TREE_PX := 192.0          # assets/village/scene/tree_a3.png 的原生边长
const TREE_RAD := 96.0          # 1:1 配 192px 贴图的半径（_prop_box 宽 = 2r）
const H9_TOL := 8.0             # 与 _mdtest/hearsay_check.gd 的 H9 同口径
const NPC_HALF_W := 16.0        # 精灵一帧 32×64、脚底对齐（player.gd / npc.gd 同源）
const NPC_H := 64.0
const NPC_GAP := 96.0

var fails := 0
var frames := {}


func _ok(cond: bool, label: String) -> void:
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	var doc: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string("res://data/frames.json"))
	for f in doc["frames"]:
		frames[String(f["id"])] = f

	_check_tree_tex("a4_2001")
	_check_tree_tex("a5_2026")
	_check_tree_solid()
	_check_a5_npcs()
	_check_no_regression()

	print("TREE_PROP_CHECK_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


## 该帧的「槐」circle（没有就回空字典）
func _tree_shape(fid: String) -> Dictionary:
	var f: Dictionary = frames.get(fid, {})
	for s in f.get("shapes", []):
		if String(s.get("type", "")) == "circle" and String(s.get("label", "")).find("槐") >= 0:
			return s
	return {}


func _center_of(sd: Dictionary) -> Vector2:
	var cp: Array = sd.get("center", [0, 0])
	return Vector2(float(cp[0]), float(cp[1]))


func _canopy(sd: Dictionary) -> Rect2:
	var c := _center_of(sd)
	var r := float(sd.get("radius", 0.0))
	return Rect2(c - Vector2(r, r), Vector2(r, r) * 2.0)


## 树干线 = 树根所在地 = 环岛圆心（world_view._circle_sort_y 同口径：立着的树取 center.y+1，
## 因为树干底边钉在圆心，深度基准就是圆心）。旧口径 center.y+radius*0.15 已随锚点改动废弃。
func _trunk_y(sd: Dictionary) -> float:
	return _center_of(sd).y + 1.0


func _check_tree_tex(fid: String) -> void:
	var sd := _tree_shape(fid)
	_ok(not sd.is_empty(), "%s 有「槐」circle" % fid)
	if sd.is_empty():
		return
	var label := String(sd.get("label", ""))
	var rad := float(sd.get("radius", 0.0))
	var c := _center_of(sd)

	# 2026-12-01：树冠放大到盖住环道（用户要求），半径不再固定 96 —— 只验
	# 「贴图尺寸 ≈ 直径」与「冠心 = 圆心」，具体数字留在 frames.json 里可调。
	_ok(rad >= 96.0, "T1 %s 半径 %.0f ≥ 96（树冠至少盖过环岛内圈）" % [fid, rad])

	var tex := WorldView._prop_tex(fid, label, rad)
	_ok(tex != null, "T1 %s _prop_tex 非 null（label=%s r=%.0f）" % [fid, label, rad])
	if tex == null:
		return
	var want_px := rad * 2.0
	# 2026-12-01 锚点改动（用户：树干底边钉在环心、保留树干）：贴图换成 3/4 视角完整树，
	# 宽度仍按直径（水平居中于圆心），高度随美术出图变（不再凑成正方），
	# **底边**贴 center.y —— 所以旧断言「盒是 want_px 正方 / 盒心 = 圆心」必须改。
	_ok(absf(tex.get_width() - want_px) <= 8.0,
		"T1 %s 原生贴图宽 %.0f 与直径 %.0f 相当（±8，1:1 贴不缩放）"
		% [fid, tex.get_width(), want_px])

	var box := WorldView._prop_box_tex(c, tex)
	_ok(is_equal_approx(box.size.x, tex.get_width()) and is_equal_approx(box.size.y, tex.get_height()),
		"T1 %s _prop_box_tex = %.0f×%.0f（宽高 = 原生贴图，TREE_WIDTH_K=1 不缩放）"
		% [fid, box.size.x, box.size.y])
	# 树冠居中：水平对齐圆心；竖直方向锚在**底边**（树干根 = 环岛圆心）
	_ok(absf(box.get_center().x - c.x) <= 0.5,
		"T1 %s 贴图水平居中于圆心（盒中 x %.1f / 圆心 x %.1f）" % [fid, box.get_center().x, c.x])
	_ok(absf(box.position.y + box.size.y - c.y) <= 0.5,
		"T1 %s 贴图底边 = 环岛圆心 y（底 %.1f / 圆心 %.1f / 深度基准 %.1f）"
		% [fid, box.position.y + box.size.y, c.y, _trunk_y(sd)])
	_ok(box.position.y < c.y - box.size.y * 0.5,
		"T1 %s 冠面在圆心以北（盒顶 %.1f，比圆心高 %.0f）" % [fid, box.position.y, c.y - box.position.y])

	# 画法对齐：烘焙器（tools/bake_world_scene.gd → WorldSceneSpec.kind_texture）走的是
	# 同一个 _prop_tex，所以运行期与烘焙产物必须一致 —— 这里直接再验一次 kind 解析。
	_ok(AssetDraw.scene_tex(fid, "tree") != null, "T1 %s AssetDraw.scene_tex(tree) 非 null" % fid)


func _check_tree_solid() -> void:
	for fid in ["a4_2001", "a5_2026"]:
		var sd := _tree_shape(fid)
		if sd.is_empty():
			continue
		_ok(not bool(sd.get("solid", true)),
			"槐不是碰撞体 %s（T5 的前提：只改画不改走）" % fid)


func _check_a5_npcs() -> void:
	var sd := _tree_shape("a5_2026")
	if sd.is_empty():
		return
	var canopy := _canopy(sd)
	var trunk_y := _trunk_y(sd)

	var doc: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string("res://data/npc.json"))
	var got := {}
	for n in doc["npcs"]:
		if String(n["frame"]) == "a5_2026":
			got[String(n["id"])] = n

	_ok(got.size() == 2, "a5 有 2 个 NPC（实际 %d）" % got.size())
	if got.size() != 2:
		return

	for nid in ["w3", "m3"]:
		var n: Dictionary = got.get(nid, {})
		var pos := Vector2(float(n["pos"][0]), float(n["pos"][1]))
		var body := Rect2(pos - Vector2(NPC_HALF_W, NPC_H), Vector2(NPC_HALF_W * 2.0, NPC_H))
		var covered := canopy.intersects(body)
		var in_front := pos.y > trunk_y
		_ok(not covered or in_front,
			"T2 a5 %s @(%.0f,%.0f) 不被树冠盖住（与树冠盒交叠=%s，脚 y=%.0f 树干线=%.0f，靠「在树前面」过关=%s）"
			% [nid, pos.x, pos.y, covered, pos.y, trunk_y, in_front])
		_ok(not canopy.has_point(pos) or in_front,
			"§3.3 a5 %s 的落点不在树冠盒内（盒=%s）" % [nid, canopy])

	# zone 中点（H9）
	var mid := (Vector2(float(got["w3"]["pos"][0]), float(got["w3"]["pos"][1]))
		+ Vector2(float(got["m3"]["pos"][0]), float(got["m3"]["pos"][1]))) * 0.5
	var zone := {}
	for h in frames["a5_2026"].get("hearsay", []):
		if String(h.get("scene", "")) == "a5_road":
			zone = h
	_ok(not zone.is_empty(), "a5 有 a5_road 旁听 zone")
	if not zone.is_empty():
		var at := Vector2(float(zone["at"][0]), float(zone["at"][1]))
		_ok(at.distance_to(mid) <= H9_TOL,
			"H9 zone at=(%.0f,%.0f) 与 NPC 中点 (%.0f,%.0f) 距离 %.2f ≤ %.0f"
			% [at.x, at.y, mid.x, mid.y, at.distance_to(mid), H9_TOL])

	# 换点不该顺手改朝向：w3 仍 left、m3 仍 right
	_ok(String(got["w3"]["facing"]) == "left", "a5 w3 facing 保持 left（实际 %s）" % got["w3"]["facing"])
	_ok(String(got["m3"]["facing"]) == "right", "a5 m3 facing 保持 right（实际 %s）" % got["m3"]["facing"])

	var d := Vector2(float(got["w3"]["pos"][0]), float(got["w3"]["pos"][1])).distance_to(
		Vector2(float(got["m3"]["pos"][0]), float(got["m3"]["pos"][1])))
	_ok(d >= NPC_GAP - 0.001, "a5 两人间距 %.1f ≥ %.0f" % [d, NPC_GAP])


func _check_no_regression() -> void:
	# a1–a3 的槐不许因为加了 a4/a5 条目而掉贴图
	for fid in ["a1_1926", "a2_1951", "a3_1976"]:
		var sd := _tree_shape(fid)
		if sd.is_empty():
			continue
		var tex := WorldView._prop_tex(fid, String(sd.get("label", "")), float(sd.get("radius", 0.0)))
		_ok(tex != null, "回归 %s 的槐仍命中贴图" % fid)

	# 本轮只接「槐」：a4/a5 的河/路/田/井 仍走色块降级
	for kind in ["river", "road", "field", "well"]:
		_ok(AssetDraw.scene_tex("a4_2001", kind) == null,
			"a4 的 %s 仍无色块以外的贴图（回归 asset_draw_check:217）" % kind)
		_ok(AssetDraw.scene_tex("a5_2026", kind) == null, "a5 的 %s 仍走色块降级" % kind)