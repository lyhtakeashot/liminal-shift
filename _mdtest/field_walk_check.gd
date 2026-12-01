extends SceneTree

## 操场可走回归（2026-12-01）。
##
## 用户实测：学校（house id = "school"，A5 帧）的操场「还是实体，无法穿过」。
## 真因不是墙 —— grid_of() 第 18 行 x=18 本来就有门；是操场房间 [1,19,36,28] 里
## **56 件 1×1 的「跑道」贴花**被当成家具参与碰撞，整条跑道变成 56 个实体块。
## 修法：house_shape.gd 的 FURN_NO_SOLID（跑道 = 地面贴花，只画不挡），
##       timeline.gd 的 _furniture_layers() 跳过 solid=false 的件。
##
## 本文件只验「人真的走得到、走过去」——不用 is_walkable 点几个点，而是
## **在 2px 格点上 BFS 出一条路，再让 tl.move_space() 一步一步走完**：
##   [1] 跑道贴花还在画（furniture_rects 里 56 件）但不在碰撞层里
##   [2] 地面立着的实物照旧挡人（升旗台 / 主席台）
##   [3] 门厅格 (18,17) → 操场中心格 (18,23)：真实走通
##   [4] 操场上三组点：东西向 / 南北向 / 斜向，各自真实走通
##
## 为什么不只判端点 is_walkable：端点可走 ≠ 走得过去（旧版两端都"可走"，
## 中间 56 个方块挡死）。BFS + move_space 才能证明「真有路」。

const Timeline = preload("res://scripts/timeline.gd")
const FrameData = preload("res://scripts/frame_data.gd")
const HouseShape = preload("res://scripts/house_shape.gd")

const TILE := 32.0
## 学校在 A5 帧里的世界起点（frames.json shapes[].pos）
const SCHOOL_POS := Vector2(896, 1920)
## BFS / 行走步长：2px。门洞 32px、身体半径 11 ⇒ 可走中心带只有 ±5px，
## 8px 格点会直接错过门洞中心线，2px 才稳定穿门。
const STEP := 2.0
const PAD := 256.0
const RUNWAY := "跑道"

var fails := 0
var total := 0


func _ok(cond: bool, msg: String) -> void:
	total += 1
	if cond:
		print("  OK   " + msg)
	else:
		fails += 1
		print("  FAIL " + msg)


func _note(msg: String) -> void:
	print("  ---- " + msg)


## 格坐标 → 格心世界坐标（格坐标是 houses_data.json 的绝对格坐标）。
func _cell(cx: int, cy: int) -> Vector2:
	return SCHOOL_POS + Vector2(float(cx) + 0.5, float(cy) + 0.5) * TILE


func _init() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FIELD_WALK_DONE fails=1")
		quit(1)
		return
	var fi := -1
	for i in tl.frames.size():
		if tl.frames[i].id == "a5_2026":
			fi = i
	if fi < 0:
		print("  FAIL 帧表里没有 a5_2026")
		print("FIELD_WALK_DONE fails=1")
		quit(1)
		return
	tl.index = fi
	tl.phasing = false
	print("=== 操场可走检查（frame=%s R=%.1f）===" % [tl.current().id, FrameData.CHAR_RADIUS])

	_data_and_collision(tl, fi)
	_solids(tl)
	_walk_cases(tl)

	print("")
	if fails == 0:
		print("FIELD_WALK_DONE fails=0")
	else:
		print("FIELD_WALK_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


# ---------------------------------------------------------------- 数据 / 碰撞层

func _data_and_collision(tl, fi: int) -> void:
	print("")
	print("[1] 跑道贴花：照画、但不挡人")
	var data := HouseShape.house("school")
	var rects := HouseShape.furniture_rects(data, SCHOOL_POS)
	var runway_all := 0
	var runway_nosolid := 0
	for item in rects:
		var fd: Dictionary = item
		if String(fd["name"]) != RUNWAY:
			continue
		runway_all += 1
		if not bool(fd.get("solid", true)):
			runway_nosolid += 1
	_ok(runway_all == 56, "furniture_rects 里跑道贴花仍有 %d 件（应为 56，贴图不许消失）" % runway_all)
	_ok(runway_nosolid == runway_all, "56 件跑道全部 solid=false（%d/%d）" % [runway_nosolid, runway_all])

	var layers: Array = tl._furniture_layers(fi)
	var in_layer := 0
	var layer_n := 0
	for l in layers:
		var ld: Dictionary = l
		if String(ld["id"]) != "school":
			continue
		layer_n = (ld["rects"] as Array).size()
		for br in ld["rects"]:
			var b: Rect2 = br
			# 跑道格逐格 32×32；用「格心落在哪件跑道里」反查
			for item in rects:
				var fd2: Dictionary = item
				if String(fd2["name"]) == RUNWAY and (fd2["rect"] as Rect2).is_equal_approx(b):
					in_layer += 1
					break
	_ok(in_layer == 0, "碰撞层里一件跑道都没有（实际 %d 件；学校碰撞层共 %d 件）" % [in_layer, layer_n])
	_ok(layer_n == rects.size() - runway_all,
		"学校碰撞层件数 = 家具总数 − 跑道（%d = %d − %d）" % [layer_n, rects.size(), runway_all])


func _solids(tl) -> void:
	print("")
	print("[2] 操场里立着的实物照旧挡人（只拆地面贴花，不拆实物）")
	var flag := _cell(3, 19)      # 升旗台 [3,19,2,2]
	var stage := _cell(24, 19)    # 主席台 [21,19,8,2]
	_ok(not tl.is_walkable(flag), "升旗台中心 %s 不可走" % str(flag))
	_ok(not tl.is_walkable(stage), "主席台中心 %s 不可走" % str(stage))
	var mid := _cell(18, 23)      # 操场中心（跑道直段内）
	_ok(tl.is_walkable(mid), "操场中心 %s 可走（跑道格已放行）" % str(mid))


# ---------------------------------------------------------------- 真实行走

func _walk_cases(tl) -> void:
	print("")
	print("[3] 门厅 → 操场（真实行走）")
	var hall := _cell(18, 17)
	var field := _cell(18, 23)
	_ok(tl.is_walkable(hall), "门厅格 (18,17) 中心 %s 可站" % str(hall))
	_walk(tl, "门厅(18,17) → 操场中心(18,23)", hall, field)

	print("")
	print("[4] 操场内三组点（真实行走）")
	# 东-西：横穿跑道直段
	_walk(tl, "东西向 (5,24) → (30,24)", _cell(5, 24), _cell(30, 24))
	# 南-北：从北侧空地穿到南侧（x=32 避开主席台 / 剪彩台 / 花篮）
	_walk(tl, "南北向 (32,20) → (32,27)", _cell(32, 20), _cell(32, 27))
	# 斜向：西南角 → 东北角（避开 x=21..30,y=19..20 的主席台 / 剪彩台）
	_walk(tl, "斜向 (4,27) → (33,19)", _cell(4, 27), _cell(33, 19))


## 2px 格点上 BFS 出一条路 → 用 move_space() 一步步走完。
func _walk(tl, label: String, from: Vector2, to: Vector2) -> void:
	var start_ok: bool = tl.is_walkable(from)
	var end_ok: bool = tl.is_walkable(to)
	if not start_ok or not end_ok:
		_ok(false, "%s：端点不可走（起点 %s=%s / 终点 %s=%s）" % [
			label, str(from), str(start_ok), str(to), str(end_ok)])
		return

	var path := _bfs(tl, from, to)
	if path.is_empty():
		_ok(false, "%s：BFS 找不到路（端点可走但走不通）" % label)
		return

	# 真实行走：从起点出发，按路径逐步 move_space（每步 2px，分轴推进）
	tl.phasing = false
	tl.char_pos = from
	var blocked_steps := 0
	var drift := 0.0
	var p := from
	for i in range(1, path.size()):
		var want: Vector2 = path[i]
		p = tl.move_space(want - p)
		if p.distance_to(want) > 0.01:
			blocked_steps += 1
		drift = maxf(drift, p.distance_to(want))
		if not tl.solid_free(p):
			blocked_steps += 1
	var dist := p.distance_to(to)
	var went := from.distance_to(p)
	_ok(blocked_steps == 0 and dist <= STEP + 0.01,
		"%s：走通（路径 %d 步 / %.0fpx，被挡 %d 步，落点偏差 %.1fpx）" % [
			label, path.size() - 1, went, blocked_steps, dist])


## 4-邻接 BFS（格点 = 世界坐标整 2px）。
## 只搜 from/to 外扩 PAD 的框，够覆盖学校操场与门厅之间的路。
func _bfs(tl, from: Vector2, to: Vector2) -> Array:
	var r := FrameData.CHAR_RADIUS
	var bx0 := clampf(minf(from.x, to.x) - PAD, r, tl.world_size.x - r)
	var bx1 := clampf(maxf(from.x, to.x) + PAD, r, tl.world_size.x - r)
	var by0 := clampf(minf(from.y, to.y) - PAD, r, tl.world_size.y - r)
	var by1 := clampf(maxf(from.y, to.y) + PAD, r, tl.world_size.y - r)

	var s := _k(from)
	var t := _k(to)
	var i0 := _k(Vector2(bx0, by0))
	var i1 := _k(Vector2(bx1, by1))

	var prev := {s: s}
	var queue: Array = [s]
	var head := 0
	var dirs := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
	var found := false
	while head < queue.size():
		var cur: Vector2i = queue[head]
		head += 1
		if cur == t:
			found = true
			break
		for d in dirs:
			var nb: Vector2i = cur + d
			if nb.x < i0.x or nb.x > i1.x or nb.y < i0.y or nb.y > i1.y:
				continue
			if prev.has(nb):
				continue
			if not tl.is_walkable(Vector2(float(nb.x) * STEP, float(nb.y) * STEP)):
				continue
			prev[nb] = cur
			queue.append(nb)
	if not found:
		return []

	var back: Array = []
	var node: Vector2i = t
	while true:
		back.append(Vector2(float(node.x) * STEP, float(node.y) * STEP))
		if node == s:
			break
		node = prev[node]
	back.reverse()
	# 起点用调用方给的精确点（格点对齐时两者相同）
	back[0] = from
	return back


func _k(p: Vector2) -> Vector2i:
	return Vector2i(int(round(p.x / STEP)), int(round(p.y / STEP)))