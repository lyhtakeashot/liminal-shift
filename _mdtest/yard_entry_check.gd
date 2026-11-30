extends SceneTree
## 院门可达门禁 Y0–Y4（2026-11-30 用户实测：「四合院没有可以进入的路，门好像都被封上了」）。
##
## 起因：`_mdtest/door_walk_check.gd` 的 D2 只从「门洞门外 3 格」出发、且只认 'D'，
##       不认院门 'G'，也不问「人到底能不能从院外走进院内」。`shen_a5`（2026 帧）数据里
##       gate=[] doors=[] —— 字面上一个入口都没有，D2 直接 SKIP 过去了，所以全绿。
##
## 本门禁的口径（**不放宽任何容差**，没有「门洞附近豁免」这类特判）：
##   · 玩家真实碰撞体 = `FrameData.CHAR_RADIUS` = 11 ⇒ 22×22 方框（不是格心点）；
##   · 站立判定 = `Timeline.solid_free()`（= 帧 is_free + 家具层 furniture_free），
##     把玩家中心放在**格心**上算 —— 墙都是 32px 整格对齐，22 方框在格心只与本格墙相交，
##     所以「格心可站」就是「这一整格能站」的精确等价，不是近似；
##   · 连通性 = 世界格图 4 邻 BFS，起点 = lot 外**一圈**（lot 四邻各 1 格）里的可站格。
##     任意一条从院外进屋的真实路径都必须穿过这一圈里的某个可站格，
##     所以「从这一圈出发的多源 BFS 能到」==「院外能走到」。反过来也成立（不会漏判通过）。
##
## 四条判定（每帧每栋三条 + 一条数据自检）：
##   Y0  22 栋定义里，有房间或家具的房子必须声明 gate 或 doors（字面上得有入口）
##   Y1  该栋每个 gate 格：本身可站，且从院外 1 格可站格出发 BFS 可达
##   Y2  该栋至少一个 'D' 门洞格可达（数据里一个 'D' 都没有 ⇒ 直接红）
##   Y3  该栋至少一个室内 '.' 格可达
##   Y4  整帧汇总（可站格 / 可达格 / 阻断清单）
##
## 跑法：
##   cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" \
##     --headless --path . -s res://_mdtest/yard_entry_check.gd > lab\_out_yard_entry_check.txt 2>&1"
## 末行：YARD_ENTRY_DONE fails=N checks=M frames=5 houses=100 gates=.. doors=..
##
## ⚠️ 走不通时必须打印「阻断坐标 + 原因」（墙 / 家具名 / 门洞太窄），
##    原因从**同一份数据**反查（solid_rects 归属哪栋、家具 rect 归属哪件），不猜。

const Timeline = preload("res://scripts/timeline.gd")
const HouseShape = preload("res://scripts/house_shape.gd")
const FrameData = preload("res://scripts/frame_data.gd")

const TILE := 32.0
const DIRS := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
## 空壳房（只有地基、没有房间和家具）不要求有入口 —— 玩家永远进不去看不见。
## 判据走字段（rooms + furniture 都空），不写死 id。
var fails: int = 0
var checks: int = 0
var tl

var cols: int = 0
var rows: int = 0

## 一帧内复用的缓存（换帧清空）。
var _free: Dictionary = {}        # Vector2i 世界格 -> bool（tl.solid_free 的格心结果）
var _wall_owner: Dictionary = {}  # Vector2i 世界格 -> 墙所属 house id（诊断用）

var houses_checked: int = 0
var gates_total: int = 0
var doors_total: int = 0


func _init() -> void:
	tl = Timeline.new()
	if not tl.load_frames():
		print("FAIL Y-load load_frames")
		print("YARD_ENTRY_DONE fails=1 checks=1 frames=0 houses=0 gates=0 doors=0")
		quit(1)
		return
	tl.phasing = false
	cols = int(float(tl.world_size.x) / TILE)
	rows = int(float(tl.world_size.y) / TILE)
	print("frames=%d world=%s grid=%dx%d cells=%d CHAR_RADIUS=%.1f body=%.0fx%.0f" % [
		tl.frames.size(), str(tl.world_size), cols, rows, cols * rows,
		FrameData.CHAR_RADIUS, FrameData.CHAR_RADIUS * 2.0, FrameData.CHAR_RADIUS * 2.0])
	_y0()
	for fi in tl.frames.size():
		_frame(fi)
	print("")
	print("YARD_ENTRY_DONE fails=%d checks=%d frames=%d houses=%d gates=%d doors=%d" % [
		fails, checks, tl.frames.size(), houses_checked, gates_total, doors_total])
	quit(1 if fails > 0 else 0)


func _ok(cond: bool, id: String, msg: String) -> void:
	checks += 1
	if cond:
		print("PASS %s %s" % [id, msg])
	else:
		fails += 1
		print("FAIL %s %s" % [id, msg])


# ---------------------------------------------------------------- Y0
## 数据自检：不放在帧里的定义也要查 —— shen_a5 的毛病就是数据里根本不写门。
func _y0() -> void:
	print("")
	print("== [Y0] 数据自检：有内容（房间或家具）的房子必须声明 gate 或 doors ==")
	var all := HouseShape.load_all()
	var ids: Array = all.keys()
	ids.sort()
	var bad: Array = []
	var placed := {}
	for fi in tl.frames.size():
		for s in tl.frames[fi].shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) == "house":
				placed[String(sd.get("id", ""))] = true
	var shells: Array = []
	for id in ids:
		var d: Dictionary = all[id]
		var nrooms: int = (d.get("rooms", []) as Array).size()
		var nfurn: int = (d.get("furniture", []) as Array).size()
		var ngate: int = (d.get("gate", []) as Array).size()
		var ndoor: int = (d.get("doors", []) as Array).size()
		if nrooms + nfurn == 0:
			shells.append(String(id))
			continue
		if ngate + ndoor == 0:
			bad.append("%s(gate=0 doors=0 rooms=%d furn=%d placed=%s)" % [
				String(id), nrooms, nfurn, "yes" if placed.has(String(id)) else "no"])
	_ok(bad.is_empty(), "Y0 入口声明",
		"%d 栋定义（已放置 %d 栋）：无任何入口 %d 栋%s；空壳 %d 栋不要求（%s）" % [
			ids.size(), placed.size(), bad.size(),
			"" if bad.is_empty() else " | " + " ; ".join(bad),
			shells.size(), ", ".join(shells)])


# ---------------------------------------------------------------- 一帧
func _frame(fi: int) -> void:
	var fid := String(tl.frames[fi].id)
	tl.index = fi
	var t0 := Time.get_ticks_msec()
	_build_cache(fi)
	var stand := 0
	for k in _free.keys():
		if bool(_free[k]):
			stand += 1
	print("")
	print("== [frame %s] 世界可站格 %d / %d（%.0f ms）==" % [
		fid, stand, cols * rows, float(Time.get_ticks_msec() - t0)])
	var hs := _houses(fi)
	for h in hs:
		var hd: Dictionary = h
		var hid := String(hd["id"])
		var data: Dictionary = hd["data"]
		var pos: Vector2 = hd["pos"]
		var grid: Array = HouseShape.grid_of(data)
		var x0 := int(data.get("lot", [0, 0, 0, 0])[0])
		var y0 := int(data.get("lot", [0, 0, 0, 0])[1])
		var x1 := int(data.get("lot", [0, 0, 0, 0])[2])
		var y1 := int(data.get("lot", [0, 0, 0, 0])[3])

		if not bool(hd["solid"]):
			print("SKIP %s/%s 数据 solid=false（不挡人，不做院门门禁）" % [fid, hid])
			continue
		houses_checked += 1

		# ---- 起点：lot 外 1 格环里的可站格 ----
		var seeds: Array = []
		for ly in range(y0 - 1, y1 + 2):
			for lx in range(x0 - 1, x1 + 2):
				if lx >= x0 and lx <= x1 and ly >= y0 and ly <= y1:
					continue
				var wc: Vector2i = _wcell(Vector2i(lx, ly), pos)
				if _stand(wc):
					seeds.append(wc)
		if seeds.is_empty():
			_ok(false, "Y0r %s/%s" % [fid, hid], "lot 外 1 格没有任何可站格（起点为空）")
			continue

		# ---- 多源 BFS（世界格图，4 邻）----
		var reach := {}
		var q: Array = []
		for s in seeds:
			if not reach.has(s):
				reach[s] = true
				q.append(s)
		var head := 0
		while head < q.size():
			var c: Vector2i = q[head]
			head += 1
			for d in DIRS:
				var n: Vector2i = c + (d as Vector2i)
				if reach.has(n):
					continue
				if not _stand(n):
					continue
				reach[n] = true
				q.append(n)

		var gates := _cells_of_ch(grid, "G", x0, y0)
		var doors := _cells_of_ch(grid, "D", x0, y0)
		var dots := _cells_of_ch(grid, ".", x0, y0)
		gates_total += gates.size()
		doors_total += doors.size()

		# ---- Y1：每个 gate 格可站 + 可达 ----
		if gates.is_empty():
			print("SKIP Y1 %s/%s gate=[]（数据没声明院门；见 Y0）" % [fid, hid])
		else:
			var miss: Array = []
			for lc in gates:
				var wcg: Vector2i = _wcell(lc, pos)
				if not _stand(wcg):
					miss.append("gate(%d,%d) 不可站：%s" % [
						(lc as Vector2i).x, (lc as Vector2i).y, _why(fi, wcg)])
				elif not reach.has(wcg):
					miss.append("gate(%d,%d) 不可达：%s" % [
						(lc as Vector2i).x, (lc as Vector2i).y,
						_diag(fi, pos, wcg, reach, grid, x0, y0)])
			_ok(miss.is_empty(), "Y1 %s/%s" % [fid, hid],
				"gate %d 格：院外 1 格 → 院门可站可走%s" % [gates.size(),
					"" if miss.is_empty() else " | " + " ; ".join(miss)])

		# ---- Y2：至少一个 'D' 门洞可达 ----
		var dhit: Array = []
		for lc in doors:
			if reach.has(_wcell(lc, pos)):
				dhit.append(lc)
		var dmsg := ""
		if doors.is_empty():
			dmsg = "数据里一个 'D' 都没有（grid 里没有门洞 ⇒ 院门进去了也进不了屋）"
		elif dhit.is_empty():
			var sample: Array = []
			for lc in doors:
				if sample.size() >= 3:
					break
				var wcd: Vector2i = _wcell(lc, pos)
				sample.append("D(%d,%d)%s" % [(lc as Vector2i).x, (lc as Vector2i).y,
					("可站" if _stand(wcd) else "不可站:" + _why(fi, wcd))])
			dmsg = "'D' %d 个全部不可达：%s" % [doors.size(), " ; ".join(sample)]
		_ok(not dhit.is_empty(), "Y2 %s/%s" % [fid, hid],
			"门洞 'D' %d 个 / 可达 %d 个%s" % [doors.size(), dhit.size(),
				"" if not dhit.is_empty() else " | " + dmsg])

		# ---- Y3：至少一个室内 '.' 可达 ----
		var ihit := 0
		for lc in dots:
			if reach.has(_wcell(lc, pos)):
				ihit += 1
		var imsg := ""
		if dots.is_empty():
			imsg = "grid 里没有一个室内 '.' 格（数据没有室内）"
		elif ihit == 0:
			# 诊断目标挑一个**能站**的室内格（家具压住的格子是正常占位，不是门的问题）
			var probe_lc := Vector2i(-1, -1)
			var n_stand_dots := 0
			for lc in dots:
				if _stand(_wcell(lc, pos)):
					n_stand_dots += 1
					if probe_lc.x < 0:
						probe_lc = lc
			if probe_lc.x < 0:
				imsg = "室内 '.' %d 格全部不可站（全被家具/墙占住）" % dots.size()
			else:
				imsg = "室内 '.' %d 格（其中可站 %d）全部不可达；最近阻断：%s" % [
					dots.size(), n_stand_dots,
					_diag(fi, pos, _wcell(probe_lc, pos), reach, grid, x0, y0)]
		_ok(ihit > 0, "Y3 %s/%s" % [fid, hid],
			"室内 '.' %d 格 / 可达 %d 格%s" % [dots.size(), ihit,
				"" if ihit > 0 else " | " + imsg])


# ---------------------------------------------------------------- 缓存
func _build_cache(fi: int) -> void:
	_free.clear()
	_wall_owner.clear()
	# 墙格归属：solid_rects 逐格（诊断用，哪一栋的墙挡了路）
	for h in _houses(fi):
		var hd: Dictionary = h
		var data: Dictionary = hd["data"]
		var pos: Vector2 = hd["pos"]
		if not bool(hd["solid"]):
			continue
		for r in HouseShape.solid_rects(data, pos):
			var rr: Rect2 = r
			_wall_owner[Vector2i(int(rr.position.x / TILE), int(rr.position.y / TILE))] = \
				String(hd["id"])
	for gy in rows:
		for gx in cols:
			var c := Vector2i(gx, gy)
			_free[c] = tl.solid_free(_center(c))


func _center(c: Vector2i) -> Vector2:
	return Vector2(float(c.x) * TILE + TILE * 0.5, float(c.y) * TILE + TILE * 0.5)


func _stand(c: Vector2i) -> bool:
	return bool(_free.get(c, false))


func _wcell(local: Vector2i, pos: Vector2) -> Vector2i:
	return Vector2i(int(pos.x / TILE) + (local as Vector2i).x,
		int(pos.y / TILE) + (local as Vector2i).y)


func _cells_of_ch(grid: Array, want: String, x0: int, y0: int) -> Array:
	var out: Array = []
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			if row[i] == want:
				out.append(Vector2i(x0 + i, y0 + j))
	return out


# ---------------------------------------------------------------- 诊断
## 这个格为什么站不住：墙（哪栋）/ 家具（哪件）/ 其他（非房子矩形、世界边界）。
func _why(fi: int, c: Vector2i) -> String:
	if _wall_owner.has(c):
		return "墙格（%s 的墙）" % String(_wall_owner[c])
	var center := _center(c)
	var fr := _furn_at(fi, center)
	if not fr.is_empty():
		return "家具「%s」（%s）" % [String(fr["name"]), String(fr["id"])]
	if not tl.in_world(center):
		return "世界边界外"
	return "其他阻挡矩形（非墙/非家具）"


## 目标格不可达时：找出「目标所在连通块」与「院外可达集」之间最近的一对格，
## 沿直线报第一处不可站格 + 原因（这就是玩家被挡住的位置）。
func _diag(fi: int, pos: Vector2, target: Vector2i, reach: Dictionary,
		grid: Array, x0: int, y0: int) -> String:
	if not _stand(target):
		return "目标格本身不可站（%s）" % _why(fi, target)
	# 目标侧连通块（局部搜索：只在本栋 lot 外扩 2 格内，够用且快）
	var comp := {target: true}
	var q: Array = [target]
	var head := 0
	while head < q.size():
		var c: Vector2i = q[head]
		head += 1
		for d in DIRS:
			var n: Vector2i = c + (d as Vector2i)
			if comp.has(n) or not _stand(n):
				continue
			comp[n] = true
			q.append(n)
	# 最近的一对（comp 里某格 ↔ reach 里某格）
	var best := 1 << 30
	var best_c := target
	var best_r := target
	for cc in comp.keys():
		var a: Vector2i = cc
		# reach 里离 a 最近的格：先看 a 的四邻（绝大多数封死情形最近距离就是 1~3）
		for rr in reach.keys():
			var b: Vector2i = rr
			var dist: int = absi(a.x - b.x) + absi(a.y - b.y)
			if dist < best:
				best = dist
				best_c = a
				best_r = b
				if dist == 1:
					break
		if best == 1:
			break
	# 直线上的第一处不可站格
	var line := _line_cells(best_c, best_r)
	for i in range(1, line.size() - 1):
		var mid: Vector2i = line[i]
		if not _stand(mid):
			var axes := ""
			var nb: Array = []
			for d in DIRS:
				var n2: Vector2i = mid + (d as Vector2i)
				nb.append("%s" % ("通" if _stand(n2) else "堵"))
			axes = " 四邻[右%s左%s下%s上%s]" % [nb[0], nb[1], nb[2], nb[3]]
			return "卡在 (%d,%d) 原因=%s%s（可达格 (%d,%d) ↔ 目标块 (%d,%d)，直线距离 %d 格）" % [
				mid.x, mid.y, _why(fi, mid), axes,
				best_r.x, best_r.y, best_c.x, best_c.y, best]
	return "目标块 (%d,%d) 与可达集 (%d,%d) 之间没有不可站格，但连通与否异常（间距 %d）" % [
		best_c.x, best_c.y, best_r.x, best_r.y, best]


## 两格之间的整数直线格（Bresenham，含两端）。
func _line_cells(a: Vector2i, b: Vector2i) -> Array:
	var out: Array = []
	var dx: int = absi(b.x - a.x)
	var dy: int = -absi(b.y - a.y)
	var sx: int = 1 if a.x < b.x else -1
	var sy: int = 1 if a.y < b.y else -1
	var err: int = dx + dy
	var p: Vector2i = a
	while true:
		out.append(p)
		if p == b:
			break
		var e2: int = err * 2
		if e2 >= dy:
			err += dy
			p = Vector2i(p.x + sx, p.y)
		if e2 <= dx:
			err += dx
			p = Vector2i(p.x, p.y + sy)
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


## 这一点被哪件家具压住（判定与 timeline.furniture_free 完全一致：
## 家具矩形内收 FURN_INSET 后与 22×22 探针求交，粗筛是「中心点落在该栋 lot 内」）。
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
				}
	return {}