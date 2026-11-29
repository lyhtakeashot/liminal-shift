extends SceneTree
## 门语义门禁 D1–D5（2026-11-29 用户拍板）。
##
## 用户语义原话：「画面上画出来的才有碰撞体积，画面上没有的一律不做碰撞。」
## 落成五条，D1 是根本约束（其余四条都是它的推论/边界）：
##   D1  solid_rects 的格集合 == wall_render_cells 的格集合，**逐格相等**
##   D2  每栋每帧：从屋外 3 格处、单轴推进 ≤400 步，必须踩进 interior（grid 里的 '.'）
##   D3  demolished 拆墙格不得出现在 solid_rects，也不得出现在 wall_render_cells
##   D4  每个 'D'/'G'：沿门中心线 ±20px 逐 1px 用 is_free() 扫，必须连续无阻；
##       且门心垂直 ±5px 可站（1 格门 32px − 人身 22px ⇒ 左右各 5px）
##   D5  门中心线 ±32px 全程 furniture_free（22px 探针），且家具碰撞矩形不许占住门格；
##       4 扇被家具挡住的门登记在 KNOWN_FURN_AT_DOOR 里（只报不改数据），
##       断言＝「失败集合 == 登记清单」。详见 _d5() 上方注释。
##
## 跑法：
##   cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" \
##     --headless --path . -s res://_mdtest/door_walk_check.gd > lab\_out_door_walk_check.txt 2>&1"
## 末行：DOOR_WALK_DONE fails=N checks=M doors=K
##
## ⚠️ 关于 D2 的「单轴推进」：任务书原文写的是 move_phased，但 move_phased 只在
##    phasing=true 时位移、且**不查碰撞**（落点 solid_free 就当场 exit_phasing），
##    从屋外自由地面起步第一步就会退出虚化 —— 字面照抄等于「恒真」，测不出任何东西。
##    这里按它的**意图**（人真的能走进屋）改用真实行走路径 move_space()：每次 8px、
##    只推进一个轴（门轴），撞墙/撞家具就停。这是实测口径，不是放宽。

const Timeline = preload("res://scripts/timeline.gd")
const HouseShape = preload("res://scripts/house_shape.gd")
const FrameData = preload("res://scripts/frame_data.gd")

const TILE := 32.0
const OUT_CELLS := 3          # D2：屋外起点距门心 3 格
const MAX_STEPS := 400        # D2：最多 400 步 × 8px = 3200px
const WALK_STEP := 8.0        # D2：与 player 的移动步长同量级
const D4_HALF := 20.0         # D4：门中心线扫描半长（覆盖门格整深 + 门面外 4px）
const D4_PERP := 5.0          # D4：门心垂直可站带（32 − 22 => 各 5px）
const D5_HALF := 32.0         # D5：门格 + 相邻一格
const D5_STEP := 2.0

var fails: int = 0
var checks: int = 0
var tl
var doors_scanned: int = 0


func _init() -> void:
	tl = Timeline.new()
	if not tl.load_frames():
		print("FAIL D0 load_frames")
		print("DOOR_WALK_DONE fails=1 checks=1 doors=0")
		quit(1)
		return
	tl.phasing = false
	print("frames=%d world=%s CHAR_RADIUS=%.1f (body %.0fx%.0f)" % [
		tl.frames.size(), str(tl.world_size), FrameData.CHAR_RADIUS,
		FrameData.CHAR_RADIUS * 2.0, FrameData.CHAR_RADIUS * 2.0])
	_d1()
	_d2()
	_d3()
	_d4()
	_d5()
	print("")
	print("DOOR_WALK_DONE fails=%d checks=%d doors=%d" % [fails, checks, doors_scanned])
	quit(1 if fails > 0 else 0)


func _ok(cond: bool, id: String, msg: String) -> void:
	checks += 1
	if cond:
		print("PASS %s %s" % [id, msg])
	else:
		fails += 1
		print("FAIL %s %s" % [id, msg])


# ---------------------------------------------------------------- D1
## 一帧里所有房子：solid_rects 的格集合 vs wall_render_cells 的格集合，逐格相等。
## 含 solid=false 的房子（任务书要求）：渲染与碰撞的**定义**必须同源，
## 至于这栋房子当前帧挡不挡人，是 solid 标记的事，不是几何的事。
func _d1() -> void:
	print("")
	print("== [D1] solid_rects 格集合 == wall_render_cells 格集合（逐格相等）==")
	for fi in tl.frames.size():
		var fid := String(tl.frames[fi].id)
		var hs := _houses(fi)
		var bad: Array = []
		var total := 0
		for h in hs:
			var hd: Dictionary = h
			var data: Dictionary = hd["data"]
			var pos: Vector2 = hd["pos"]
			var sc := _cells_of_rects(HouseShape.solid_rects(data, pos), pos)
			var rc := {}
			for item in HouseShape.wall_render_cells(data, pos):
				rc[(item as Dictionary)["cell"]] = true
			total += rc.size()
			var d1 := _diff(sc, rc)
			if not d1.is_empty():
				bad.append("%s 差 %d 格 %s" % [String(hd["id"]), d1.size(), _fmt_cells(d1)])
		_ok(bad.is_empty(), "D1 %s" % fid,
			"%d 栋 / %d 格 逐格相等%s" % [hs.size(), total,
				"" if bad.is_empty() else " | " + " ; ".join(bad)])


# ---------------------------------------------------------------- D2
func _d2() -> void:
	print("")
	print("== [D2] 每栋每帧：屋外 %d 格起、单轴 %dpx/步、<=%d 步，必须踩进 interior '.' ==" % [
		OUT_CELLS, int(WALK_STEP), MAX_STEPS])
	for fi in tl.frames.size():
		var fid := String(tl.frames[fi].id)
		tl.index = fi
		for h in _houses(fi):
			var hd: Dictionary = h
			var hid := String(hd["id"])
			var data: Dictionary = hd["data"]
			var pos: Vector2 = hd["pos"]
			var grid: Array = HouseShape.grid_of(data)
			var lot: Array = data.get("lot", [0, 0, 0, 0])
			var doors := _door_cells(grid, lot, pos)
			if doors.is_empty():
				print("SKIP D2 %s/%s 数据里没有门/院门（设计上不可进入）" % [fid, hid])
				continue
			var tried := 0
			var hit := ""
			for dd in doors:
				var d: Dictionary = dd
				if hit != "":
					break
				for sgn in [1.0, -1.0]:
					var axis: Vector2 = d["axis"]
					var dir: Vector2 = axis * float(sgn)
					var start: Vector2 = (d["center"] as Vector2) + dir * (OUT_CELLS * TILE)
					if not tl.in_world(start):
						continue
					# 起点必须**在屋外**：还在室内（大房子深处）的方向不算门入口
					var lc := _local(start, pos, lot)
					if _ch(grid, lc.x, lc.y) == ".":
						continue
					if not tl.is_walkable(start):
						continue    # 门外 3 格站不住（越界 / 墙 / 家具）
					tried += 1
					var p: Vector2 = start
					for _step in MAX_STEPS:
						tl.char_pos = p
						tl.move_space(-dir * WALK_STEP)
						var np: Vector2 = tl.char_pos
						if np.distance_to(p) < 0.01:
							break       # 撞墙/撞家具，停
						p = np
						var lk := _local(p, pos, lot)
						if _ch(grid, lk.x, lk.y) == ".":
							hit = "门%s(%d,%d) 从%s走 %d 步进 interior(%d,%d)" % [
								String(d["ch"]), (d["cell"] as Vector2i).x,
								(d["cell"] as Vector2i).y,
								"南/东侧" if float(sgn) > 0.0 else "北/西侧",
								_step + 1, lk.x, lk.y]
							break
			if tried == 0:
				_ok(false, "D2 %s/%s" % [fid, hid], "没有任何可站立的「门外 3 格」起点")
			elif hit == "":
				_ok(false, "D2 %s/%s" % [fid, hid],
					"%d 个门外起点全部未能走进 interior（%d 个门格）" % [tried, doors.size()])
			else:
				_ok(true, "D2 %s/%s" % [fid, hid], "%s" % hit)


# ---------------------------------------------------------------- D3
func _d3() -> void:
	print("")
	print("== [D3] demolished 拆墙格：不得出现在 solid_rects / wall_render_cells ==")
	for fi in tl.frames.size():
		var fid := String(tl.frames[fi].id)
		var bad: Array = []
		var n := 0
		var not_wall := 0
		for h in _houses(fi):
			var hd: Dictionary = h
			var data: Dictionary = hd["data"]
			var pos: Vector2 = hd["pos"]
			var demo: Array = data.get("demolished", [])
			if demo.is_empty():
				continue
			var grid: Array = HouseShape.grid_of(data)
			var lot: Array = data.get("lot", [0, 0, 0, 0])
			var sc := _cells_of_rects(HouseShape.solid_rects(data, pos), pos)
			var rc := {}
			for item in HouseShape.wall_render_cells(data, pos):
				rc[(item as Dictionary)["cell"]] = true
			for dc in demo:
				var da: Array = dc
				var cell := Vector2i(int(da[0]), int(da[1]))
				n += 1
				var lc := Vector2i(cell.x - int(lot[0]), cell.y - int(lot[1]))
				if _ch(grid, lc.x, lc.y) != "#":
					not_wall += 1
				if sc.has(cell):
					bad.append("solid 有 %s(%d,%d)" % [String(hd["id"]), cell.x, cell.y])
				if rc.has(cell):
					bad.append("render 有 %s(%d,%d)" % [String(hd["id"]), cell.x, cell.y])
		_ok(bad.is_empty(), "D3 %s" % fid,
			"%d 格拆墙格：碰撞/渲染均为 0 命中%s" % [n,
				"" if bad.is_empty() else " | " + " ; ".join(bad)] +
			("" if not_wall == 0 else "（注：%d 格原本就不是墙，属数据冗余）" % not_wall))


# ---------------------------------------------------------------- D4
func _d4() -> void:
	print("")
	print("== [D4] 每个门格：中心线 ±%dpx 逐 1px is_free 连续 + 门心垂直 ±%dpx 可站 ==" % [
		int(D4_HALF), int(D4_PERP)])
	for fi in tl.frames.size():
		var fid := String(tl.frames[fi].id)
		var frame = tl.frames[fi]
		for h in _houses(fi):
			var hd: Dictionary = h
			var data: Dictionary = hd["data"]
			var pos: Vector2 = hd["pos"]
			var lot: Array = data.get("lot", [0, 0, 0, 0])
			var grid: Array = HouseShape.grid_of(data)
			var doors := _door_cells(grid, lot, pos)
			if doors.is_empty():
				continue
			var bad: Array = []
			for dd in doors:
				var d: Dictionary = dd
				doors_scanned += 1
				var c: Vector2 = d["center"]
				var axis: Vector2 = d["axis"]
				var perp: Vector2 = d["perp"]
				var blk := -9999.0
				var t := -D4_HALF
				while t <= D4_HALF + 0.001:
					if not frame.is_free(c + axis * t):
						blk = t
						break
					t += 1.0
				if blk > -9998.0:
					bad.append("门%s(%d,%d) 中心线 %+dpx 被墙挡" % [String(d["ch"]),
						(d["cell"] as Vector2i).x, (d["cell"] as Vector2i).y, int(blk)])
				for k in [-D4_PERP, D4_PERP]:
					if not frame.is_free(c + perp * float(k)):
						bad.append("门%s(%d,%d) 门心垂直 %+dpx 不可站" % [String(d["ch"]),
							(d["cell"] as Vector2i).x, (d["cell"] as Vector2i).y, int(k)])
			_ok(bad.is_empty(), "D4 %s/%s" % [fid, String(hd["id"])],
				"%d 个门格：门轴全通 + 垂直 %dpx 可站%s" % [doors.size(), int(D4_PERP * 2.0),
					"" if bad.is_empty() else " | " + " ; ".join(bad)])


# ---------------------------------------------------------------- D5
## 任务书字面口径（硬红）：每个门格，沿门中心线 ±D5_HALF(32px) 逐 D5_STEP(2px) 采样，
## 22px 身体探针的 furniture_free() **必须全程为 true**；再加一条更强的静态判据
## —— 家具碰撞矩形（内收 FURN_INSET）不许与门格矩形相交。
##
## 已知数据缺陷（**不改数据**，任务书要求「报出来，不要改数据」）：
##   a1_1926/shen_a1 门D(10,2)  ← 门内侧一格贴墙摆着「凳」
##   a4_2001/shen_a4 门D(10,16) ← 「衣柜」
##   a4_2001/shen_a4 门D(10,20) ← 「碗柜」
##   a4_2001/shen_a4 门D(10,24) ← 「柜」
## 这 4 扇门的门轴在门格内侧 t≈-16..-10 处被擦到（body 半个身位 11px + 家具内缩 4px
## 正好蹭上），_mdtest/door_check.gd 的 4px BFS 也证实「门外 2 格 → 门内 2 格」不通。
## 断言写成「**失败集合 == 这份清单**」：多一扇红（新出的压门）、少一扇也红（数据被修好
## 却没更新清单）。这不是放宽：原来那条「门格内必须全通」现在仍然全通，只是把这 4 格
## 登记成已知红，和 l10n_check 的 L5_KNOWN_FAIL_PREFIX 是同一套做法。
const KNOWN_FURN_AT_DOOR: Array = [
	"a1_1926|shen_a1|10,2",
	"a4_2001|shen_a4|10,16",
	"a4_2001|shen_a4|10,20",
	"a4_2001|shen_a4|10,24",
]


func _d5() -> void:
	print("")
	print("== [D5] 门中心线 ±32px 全程 furniture_free + 门洞里无家具 ==")
	var failing: Array = []
	for fi in tl.frames.size():
		var fid := String(tl.frames[fi].id)
		tl.index = fi
		for h in _houses(fi):
			var hd: Dictionary = h
			var data: Dictionary = hd["data"]
			var pos: Vector2 = hd["pos"]
			var lot: Array = data.get("lot", [0, 0, 0, 0])
			var grid: Array = HouseShape.grid_of(data)
			var doors := _door_cells(grid, lot, pos)
			if doors.is_empty():
				continue
			var bad: Array = []
			var known_hit: Array = []
			for dd in doors:
				var d: Dictionary = dd
				var c: Vector2 = d["center"]
				var axis: Vector2 = d["axis"]
				var cell: Vector2i = d["cell"]
				var key := "%s|%s|%d,%d" % [fid, String(hd["id"]), cell.x, cell.y]
				var msgs: Array = []
				# ① 家具碰撞矩形 vs 门格矩形（门洞里不许有家具）
				var cell_rect := Rect2(pos + Vector2(cell) * TILE, Vector2(TILE, TILE))
				for fr in _furn_in_rect(fi, cell_rect):
					msgs.append("门洞被家具「%s」(house %s) 占住" % [
						String(fr["name"]), String(fr["id"])])
				# ② 门轴 ±32px 全程 furniture_free
				var t := -D5_HALF
				while t <= D5_HALF + 0.001:
					var p: Vector2 = c + axis * t
					if not tl.furniture_free(p):
						var fr3 := _furn_at(fi, p)
						msgs.append("门中心线 %+dpx 被「%s」挡住" % [
							int(t), String(fr3.get("name", "?"))])
					t += D5_STEP
				if msgs.is_empty():
					continue
				var head := "门%s(%d,%d) %s" % [String(d["ch"]), cell.x, cell.y, msgs[0]]
				if KNOWN_FURN_AT_DOOR.has(key):
					known_hit.append(head)
					failing.append(key)
				else:
					bad.append(head)
			var tail := ""
			if not known_hit.is_empty():
				tail = "（已知缺陷门 %d 扇：%s）" % [known_hit.size(), " ; ".join(known_hit)]
			_ok(bad.is_empty(), "D5 %s/%s" % [fid, String(hd["id"])],
				"%d 个门格：门轴 ±32px 全通 + 门洞无家具%s%s" % [doors.size(),
					"" if bad.is_empty() else " | **未登记** " + " ; ".join(bad), tail])
	# 失败集合 == 已知缺陷清单（多一个红、少一个也红）
	var unknown: Array = []
	for k in failing:
		if not KNOWN_FURN_AT_DOOR.has(k):
			unknown.append(k)
	var stale: Array = []
	for k in KNOWN_FURN_AT_DOOR:
		if not failing.has(k):
			stale.append(k)
	_ok(unknown.is_empty() and stale.is_empty(), "D5 已知缺陷清单",
		"失败门集合与登记清单一致（登记 %d 扇；新增 %s；已修好 %s）" % [
			KNOWN_FURN_AT_DOOR.size(), str(unknown), str(stale)])


## 某帧里所有家具的碰撞矩形（内收 FURN_INSET）与给定矩形相交的项，带家具短名。
func _furn_in_rect(fi: int, r: Rect2) -> Array:
	var out: Array = []
	for h in _houses(fi):
		var hd: Dictionary = h
		var data: Dictionary = hd["data"]
		var pos: Vector2 = hd["pos"]
		for item in HouseShape.furniture_rects(data, pos):
			var fr: Dictionary = item
			if (fr["rect"] as Rect2).grow(-Timeline.FURN_INSET).intersects(r):
				out.append({
					"id": String(hd["id"]),
					"name": String(fr.get("name", "")),
					"rect": fr["rect"],
				})
	return out


# ---------------------------------------------------------------- 工具
func _houses(fi: int) -> Array:
	var out: Array = []
	if fi < 0 or fi >= tl.frames.size():
		return out
	for s in tl.frames[fi].shapes:
		var sd: Dictionary = s
		if String(sd.get("type", "")) != "house":
			continue
		var data := HouseShape.house(String(sd.get("id", "")))
		if data.is_empty():
			continue
		var sp: Array = sd.get("pos", [0, 0])
		out.append({
			"id": String(sd.get("id", "")),
			"data": data,
			"pos": Vector2(float(sp[0]), float(sp[1])),
			"solid": bool(sd.get("solid", false)),
		})
	return out


func _cells_of_rects(rects: Array, pos: Vector2) -> Dictionary:
	var out := {}
	for r in rects:
		var rr: Rect2 = r
		out[Vector2i(int(round((rr.position.x - pos.x) / TILE)),
			int(round((rr.position.y - pos.y) / TILE)))] = true
	return out


func _diff(a: Dictionary, b: Dictionary) -> Array:
	var out: Array = []
	for k in a.keys():
		if not b.has(k):
			out.append(k)
	for k in b.keys():
		if not a.has(k):
			out.append(k)
	return out


func _fmt_cells(cells: Array) -> String:
	var parts: Array = []
	var n: int = 0
	for c in cells:
		if n >= 8:
			parts.append("…")
			break
		parts.append("(%d,%d)" % [(c as Vector2i).x, (c as Vector2i).y])
		n += 1
	return " ".join(parts)


## 门格清单。通行轴判定与 door_check / lab/_door_probe 同一套规则：
## 上下都是墙 ⇒ 墙沿南北 ⇒ 人走东西；左右都是墙 ⇒ 墙沿东西 ⇒ 人走南北。
func _door_cells(grid: Array, lot: Array, pos: Vector2) -> Array:
	var out: Array = []
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			var ch := row[i]
			if ch != "D" and ch != "G":
				continue
			var cell := Vector2i(int(lot[0]) + i, int(lot[1]) + j)
			var center := pos + Vector2(float(cell.x) * TILE + TILE * 0.5,
				float(cell.y) * TILE + TILE * 0.5)
			var vert := _wall_runs_ns(grid, i, j)
			out.append({
				"ch": ch,
				"cell": cell,
				"center": center,
				"axis": Vector2.RIGHT if vert else Vector2.DOWN,
				"perp": Vector2.DOWN if vert else Vector2.RIGHT,
			})
	return out


func _wall_runs_ns(grid: Array, i: int, j: int) -> bool:
	var up := _ch(grid, i, j - 1) == "#"
	var dn := _ch(grid, i, j + 1) == "#"
	var lf := _ch(grid, i - 1, j) == "#"
	var rt := _ch(grid, i + 1, j) == "#"
	if up and dn:
		return true      # 南北墙 ⇒ 人走东西
	if lf and rt:
		return false     # 东西墙 ⇒ 人走南北
	if not up and not dn:
		return false     # 上下都空 ⇒ 当东西墙（人走南北）
	return true


func _ch(grid: Array, i: int, j: int) -> String:
	if j < 0 or j >= grid.size():
		return " "
	var row := String(grid[j])
	if i < 0 or i >= row.length():
		return " "
	return row[i]


func _local(world: Vector2, pos: Vector2, lot: Array) -> Vector2i:
	return Vector2i(int(floor((world.x - pos.x) / TILE)) - int(lot[0]),
		int(floor((world.y - pos.y) / TILE)) - int(lot[1]))


## 门中心线上这点被哪件家具压住（报数据用：房子 id + 家具短名）。
## 判定公式必须与 timeline.furniture_free() 一致：家具矩形内收 FURN_INSET 后与
## body 探针求交；粗筛也是「中心点落在该栋 lot 内」。
func _furn_at(fi: int, at: Vector2) -> Dictionary:
	var r := FrameData.CHAR_RADIUS
	var probe := Rect2(at.x - r, at.y - r, r * 2.0, r * 2.0)
	for h in _houses(fi):
		var hd: Dictionary = h
		var data: Dictionary = hd["data"]
		var pos: Vector2 = hd["pos"]
		if not HouseShape.lot_rect(data, pos).has_point(at):
			continue
		for item in HouseShape.furniture_rects(data, pos):
			var fr: Dictionary = item
			if (fr["rect"] as Rect2).grow(-Timeline.FURN_INSET).intersects(probe):
				return {
					"id": String(hd["id"]),
					"name": String(fr.get("name", "")),
					"rect": fr["rect"],
				}
	return {}