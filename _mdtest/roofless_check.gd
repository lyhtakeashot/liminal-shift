extends SceneTree

## 残屋门禁 R1–R5（任务书 A 项）：`lu_a3` 是**只剩地基与断墙**的废墟 ——
## 走进它的占地**不许**触发室内视图 / 黑幕；墙照旧挡人；换到 A2 帧（完好房子 lu_a2）
## 同一坐标照旧是室内。
##
## 被测行为：
##   · `scripts/house_shape.gd` 的 `is_roofless(data)`（数据键 "roofless": true，全库仅 lu_a3）；
##   · `scripts/world_view.gd` 的 `refresh_interior()` 跳过残屋 ⇒ `interior_house` 为空、
##     `_iv_target` 回到 0.0；`_draw_roof()` 同口径不画屋顶板。
##
## 跑法（本机唯一可用姿势，headless 就够 —— 本脚本不取像素）：
##   cmd /c '"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path . -s res://_mdtest/roofless_check.gd > lab\_out_roofless.txt 2>&1'
##
## ⚠️ 不碰 camera_rig：相机正在被另一个 agent 重写，这里只读 world_view 的状态字段。
## ⚠️ 每次放位之后**同步**调用 refresh_interior 再读值（中间不 await），否则 main._process
##    可能在下一帧把 player.position 推回旧坐标，读到的就是上一次的结果。

const HouseShape = preload("res://scripts/house_shape.gd")

const MAIN := "res://scenes/main.tscn"
const ID_RUIN := "lu_a3"
const ID_INTACT := "lu_a2"
const ID_MILL := "mill_a3"
## frames.json 里陆家的落点（三帧同位，A3 是残屋、A2 是完好房子）。
const LU_POS := Vector2(2624, 768)
const MILL_POS := Vector2(1536, 512)
## 占地内、wings 里的空地：col 7 / row 4（A2 / A3 两帧都是「房内地面」）。
const AT_INSIDE := Vector2(2624 + 7 * 32 + 16, 768 + 4 * 32 + 16)
## 磨坊屋内空地（interior_dark_check 同款取样点）：col 7 / row 9。
const AT_MILL := Vector2(1790, 800)
## lu_a3 的墙：**改前**逐格对照（独立重算，不走 `solid_rects` 的实现）。
## 由 `_ref/houses/houses_data.json` 直接推：wings 是 (x, y, w, h)；室内 = 翼内一圈；
## 墙 = 非室内且四邻有室内格（house_shape.gd 的墙角规则）；再扣掉 partitions 的 '#'、
## 门/院门格、demolished 格 —— 得到的 41 格，按 (x, y) 数值升序。
## 这个集合一变，就说明残屋的墙被动了（本任务 A 项要求墙照旧挡人）。
const LU_WALLS := "0,1 0,2 0,4 0,5 0,7 0,8 0,9 3,0 3,10 4,0 4,10 5,0 5,2 5,4 5,5 5,8 5,9 5,10 6,0 10,0 10,1 10,3 10,4 10,8 10,9 10,10 11,0 11,10 12,0 12,5 12,10 13,0 13,5 13,10 14,1 14,2 14,4 14,5 14,7 14,8 14,9"

var fails := 0
var total := 0


func _ok(cond: bool, label: String) -> void:
	total += 1
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _initialize() -> void:
	print("=== 残屋门禁 R1–R5（lu_a3 = 废墟，A2 帧同坐标仍是室内） ===")
	# autoload 要等脚本编译后注册，先过一帧再 load。
	await process_frame

	# ---- R0：数据侧 ----
	var all := HouseShape.load_all()
	var raw: Dictionary = all.get(ID_RUIN, {})
	_ok(not raw.is_empty(), "R0a houses_data.json 里有 %s" % ID_RUIN)
	_ok(bool(raw.get("roofless", false)), "R0b %s 的 \"roofless\" = true（任务书 A 项要求的数据键）" % ID_RUIN)
	_ok(HouseShape.is_roofless(raw), "R0c is_roofless(%s) = true" % ID_RUIN)
	_ok(not HouseShape.is_roofless(all.get(ID_INTACT, {})),
		"R0d is_roofless(%s) = false（同位置的完好房子）" % ID_INTACT)

	# ---- R5：全库只有 lu_a3 带 roofless ----
	var roofed_ids: Array = []
	for hid in all.keys():
		if HouseShape.is_roofless(all[hid]):
			roofed_ids.append(String(hid))
	_ok(roofed_ids == [ID_RUIN] or (roofed_ids.size() == 1 and String(roofed_ids[0]) == ID_RUIN),
		"R5 全库 %d 栋里带 roofless 的：%s" % [all.size(), str(roofed_ids)])

	# ---- R4：lu_a3 的墙逐格不变（128 格，与独立重算一致）----
	var cells := _solid_cells(HouseShape.solid_rects(HouseShape.house(ID_RUIN), LU_POS), LU_POS)
	var got := ";".join(cells)
	var want := LU_WALLS.split(" ")
	_ok(got == ";".join(want), "R4a lu_a3 solid_rects = %d 格，逐格与改前一致" % cells.size())
	if got != ";".join(want):
		var extra: Array = []
		var lost: Array = []
		for c in cells:
			if not want.has(c):
				extra.append(c)
		for c in want:
			if not cells.has(c):
				lost.append(c)
		print("      ---- 多出来：%s" % str(extra))
		print("      ---- 少了：%s" % str(lost))
	_ok(not HouseShape.is_roofless(HouseShape.house(ID_MILL)), "R4b mill_a3 不是残屋（A 项只碰陆家）")

	# ---- 起场景 ----
	var scene: PackedScene = load(MAIN)
	var inst := scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame
	var tl = inst.get("tl")
	var world: Node = inst.get_node_or_null("CameraRig/WorldView")
	if tl == null or world == null:
		print("SCENE_BROKEN tl=%s world=%s" % [str(tl), str(world)])
		print("ROOFLESS_DONE fails=99 checks=%d" % total)
		quit(0)
		return
	print("alpha=%.2f iv_t=%.2f" % [float(world.get("interior_alpha")),
		float(world.get("_iv_t"))])

	# ---- R1/R2：A3 帧，人站在 lu_a3 占地里 ----
	tl.index = 2                     # a3_1976
	_ok(_pos_of_frame(tl, ID_RUIN) == LU_POS,
		"R1a A3 帧 %s 落点 = %s（%s）" % [ID_RUIN, str(LU_POS), str(_pos_of_frame(tl, ID_RUIN))])
	var st := _probe(inst, tl, world, AT_INSIDE)
	_ok(String(st["house"]) == "", "R1b 站在 lu_a3 占地内：interior_house 为空（不触发室内视图）")
	_ok(float(st["target"]) == 0.0, "R2a 同一次：_iv_target = 0.0（不落黑幕）")
	_ok(not bool(st["is_interior"]), "R1c is_interior() = false")
	_ok(st["hole"] == Vector2.ZERO, "R2b 洞口 = ZERO（没有可挖的室内区）")

	# ---- R3：同一坐标换到 A2 帧（完好房子 lu_a2）----
	tl.index = 1                     # a2_1951
	var st2 := _probe(inst, tl, world, AT_INSIDE)
	_ok(String(st2["house"]) == ID_INTACT,
		"R3a A2 帧同坐标：interior_house = %s（房间还是房间）" % String(st2["house"]))
	_ok(bool(st2["is_interior"]), "R3b is_interior() = true")
	_ok(float(st2["target"]) == float(world.get("interior_alpha")),
		"R3c _iv_target = %.2f（= interior_alpha，黑幕该起来）" % float(st2["target"]))

	# ---- R6：A3 帧的磨坊仍然算室内（残屋判断按栋，不是按帧）----
	tl.index = 2
	var st3 := _probe(inst, tl, world, AT_MILL)
	_ok(String(st3["house"]) == ID_MILL,
		"A3 帧磨坊屋内：interior_house = %s（skip 只认那一栋）" % String(st3["house"]))

	# ---- R7：回到残屋又变回非室内（跟着帧/坐标走，不是一次性开关）----
	var st4 := _probe(inst, tl, world, AT_INSIDE)
	_ok(String(st4["house"]) == "" and not bool(st4["is_interior"]),
		"R7 再回到 lu_a3 占地：interior_house 又为空（%s）" % String(st4["house"]))

	print("")
	print("ROOFLESS_DONE fails=%d checks=%d" % [fails, total])
	quit(1 if fails > 0 else 0)


# ---------------------------------------------------------------- 工具

## 摆位 → 同步刷新 → 读 world_view 的四项状态。中间不 await（见文件头说明）。
func _probe(inst: Node, tl, world: Node, pos: Vector2) -> Dictionary:
	tl.char_pos = pos
	inst.call("_refresh_all")
	world.call("refresh_interior")
	return {
		"house": String(world.get("interior_house")),
		"target": float(world.get("_iv_target")),
		"is_interior": bool(world.call("is_interior")),
		"hole": (world.get("_iv_hole") as Rect2).size,
	}


## 取当前帧里某栋 house 形状的落点（拿不到返回 (0,0)）。
func _pos_of_frame(tl, id: String) -> Vector2:
	var f = tl.current()
	if f == null:
		return Vector2.ZERO
	for sd in f.shapes:
		if String(sd.get("type", "")) != "house":
			continue
		if String(sd.get("id", "")) != id:
			continue
		var sp: Array = sd.get("pos", [0, 0])
		return Vector2(float(sp[0]), float(sp[1]))
	return Vector2.ZERO


## solid_rects → 按 (x, y) **数值**升序的 "x,y" 数组（与 LU_WALLS 的排法一致）。
func _solid_cells(rects: Array, pos: Vector2) -> Array:
	var pts: Array = []
	for r in rects:
		var rr: Rect2 = r
		pts.append(Vector2i(
			int(round((rr.position.x - pos.x) / HouseShape.TILE)),
			int(round((rr.position.y - pos.y) / HouseShape.TILE))))
	pts.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		return a.x < b.x if a.x != b.x else a.y < b.y)
	var out: Array = []
	for p in pts:
		var v: Vector2i = p
		out.append("%d,%d" % [v.x, v.y])
	return out