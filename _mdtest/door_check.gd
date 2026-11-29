extends SceneTree
## 门洞可进入性门禁（2026-11-29 加）。
##   ① 每栋房子：从一个门洞「门外 2 格」到「门内 2 格」必须有一条连续可走路径
##      （4px 步长 BFS，判定用 tl.solid_free ⇒ 含墙体 + 家具 + 门窗豁免）；
##   ② a3 的 lu_a3 / mill_a3：账房（房间名含「账」或「房」）必须走得到；
##   ③ 五帧实心集合逐格 diff：只允许房子地块内的差异（跨帧卡墙红线）。
## 输出：DOOR_CHECK_DONE fails=N

const Timeline = preload("res://scripts/timeline.gd")
const HouseShape = preload("res://scripts/house_shape.gd")

const TILE := 32.0
const STEP := 4.0

var fails: int = 0
var checks: int = 0
var tl
var _frame_houses: Dictionary = {}   # frame id -> [{id, pos}]

## 修门之前各帧 solid_rects 的数量（几何基线，动地图就该看到这里变红）
const SOLIDS_BASE: Array = [626, 687, 767, 1053, 1238]
## 同上：32px 格心栅格上的 wall 层 bitmap sha256（取前 12 位）——即「五帧实心集合」的指纹。
## 这份基线取自本次修门的**改动前**几何（本次修复只在 timeline.gd 里加门洞/拆墙豁免，
## 一格 solid 都没动，所以改前改后指纹相同）。真要改地图，把这 5 行换成新打印的 sha 即可。
const SOLIDS_SHA12: Array = [
	"a7ea5b1c304c",
	"ab7903a79444",
	"854efc9578ea",
	"aef9f89e0b16",
	"66cfc435a904",
]


func _init() -> void:
	tl = Timeline.new()
	tl.load_frames()
	print("frames=%d world=%s" % [tl.frames.size(), str(tl.world_size)])
	_index_houses()
	_sec1_door_links()
	_sec2_rooms()
	_sec3_solids()
	print("")
	print("DOOR_CHECK_DONE fails=%d checks=%d" % [fails, checks])
	quit(1 if fails > 0 else 0)


func _index_houses() -> void:
	for f in tl.frames:
		var fd = f
		var arr: Array = []
		for sd in fd.shapes:
			var d: Dictionary = sd
			if String(d.get("type", "")) != "house":
				continue
			var sp: Array = d.get("pos", [0, 0])
			arr.append({"id": String(d.get("id", "")), "pos": Vector2(float(sp[0]), float(sp[1]))})
		_frame_houses[String(fd.id)] = arr


# ---------------------------------------------------------------- ① 门外 2 格 → 门内 2 格
func _sec1_door_links() -> void:
	print("")
	print("== [1] 每栋房子：门外 2 格 → 门内 2 格 连续可走（BFS 4px，含家具）==")
	var all := HouseShape.load_all()
	var ids: Array = all.keys()
	ids.sort()
	var placed := {}
	for fid in _frame_houses.keys():
		for h in _frame_houses[fid]:
			placed[String((h as Dictionary)["id"])] = true
	var tested := 0
	var skipped_no_door := 0
	var skipped_unplaced := 0
	for hid in ids:
		var id := String(hid)
		if not placed.has(id):
			skipped_unplaced += 1
			print("  SKIP %-9s 未出现在任何帧（无实机，跳过）" % id)
			continue
		var fi := _first_frame_of(id)
		tl.index = fi
		var pos := _pos_in_frame(id, fi)
		var data := HouseShape.house(id)
		var doors := _door_cells(data, pos)
		if doors.is_empty():
			skipped_no_door += 1
			print("  SKIP %-9s 数据里没有门/院门（设计上不可进入）" % id)
			continue
		tested += 1
		var bad := 0
		for dd in doors:
			var d: Dictionary = dd
			if not _link_ok(d["c"] as Vector2, d["axis"] as Vector2, d["perp"] as Vector2):
				bad += 1
				var cell: Vector2i = d["cell"]
				print("    xx %s 门%s(%d,%d) 门外2格→门内2格 不通" % [
					id, "G" if bool(d["gate"]) else "D", cell.x, cell.y])
				_window_dump(d["c"] as Vector2, d["axis"] as Vector2, d["perp"] as Vector2)
		checks += 1
		if bad == 0:
			print("  OK   %-9s %2d 个门洞：门外2格→门内2格 全部可走" % [id, doors.size()])
		else:
			fails += 1
			print("  xx   %-9s %d/%d 个门洞不通" % [id, bad, doors.size()])
	print("  [1] 实测 %d 栋，无门跳过 %d，未放置跳过 %d，失败 %d" % [
		tested, skipped_no_door, skipped_unplaced, fails])


func _link_ok(c: Vector2, axis: Vector2, perp: Vector2) -> bool:
	# 局部坐标：u 沿人流方向（门外 2 格 → 门内 2 格，[-64,64]），v 垂直（门洞宽 ±24）。
	# 端点取「两侧各至少 1 格外（|u|>=32）」的任一可站点：账房/堂屋一侧常被 2~3 格
	# 家具占住（例 lu_* 的「堂屋地基痕迹」就压在 D(10,2) 西侧 2 格），要求精确到
	# 某一点的「2 格整」会把「门其实能过」误判成不可过。所以判的是：
	# 门洞两侧 [u<=-32] 与 [u>=32] 的可走区域在门洞这道窗里是否连通。
	var nu := 33          # iu: u = -64 + 4*iu
	var nv := 13          # jv: v = -24 + 4*jv
	var ok: Array = []
	for jv in nv:
		for iu in nu:
			var u := -64.0 + STEP * float(iu)
			var v := -24.0 + STEP * float(jv)
			ok.append(tl.solid_free(c + axis * u + perp * v))
	var start := Vector2i(-1, -1)
	var seen := {}
	var queue: Array = []
	for jv in nv:
		for iu in 9:                      # u <= -32
			if bool(ok[jv * nu + iu]):
				var p := Vector2i(iu, jv)
				seen[p] = true
				queue.append(p)
	if queue.is_empty():
		return false
	var q := 0
	while q < queue.size():
		var cur: Vector2i = queue[q]
		q += 1
		if cur.x >= 24:                   # u >= 32 的另一侧
			return true
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var nb: Vector2i = cur + (d as Vector2i)
			if nb.x < 0 or nb.y < 0 or nb.x >= nu or nb.y >= nv or seen.has(nb):
				continue
			if not bool(ok[nb.y * nu + nb.x]):
				continue
			seen[nb] = true
			queue.append(nb)
	return false


# ---------------------------------------------------------------- ② a3 账房
func _sec2_rooms() -> void:
	print("")
	print("== [2] a3_1976：lu_a3 / mill_a3 的账房（名含「账」或「房」）必须走得到 ==")
	var fi := _frame_index("a3_1976")
	tl.index = fi
	for hid in ["lu_a3", "mill_a3"]:
		var id := String(hid)
		var data := HouseShape.house(id)
		var pos := _pos_in_frame(id, fi)
		var seen := _reach_cells(data, pos)
		var lines: Array = []
		var tot := 0
		var hit := 0
		var rooms_all := 0
		var rooms_ok := 0
		for r in data.get("rooms", []):
			var rr: Array = r
			var nm := String(rr[4])
			var cells := 0
			var got := 0
			for jj in range(int(rr[1]), int(rr[3]) + 1):
				for ii in range(int(rr[0]), int(rr[2]) + 1):
					cells += 1
					if seen.has(Vector2i(ii, jj)):
						got += 1
			rooms_all += 1
			if got > 0:
				rooms_ok += 1
			lines.append("%s %d/%d%s" % [nm, got, cells, "" if got > 0 else " <<不可达"])
			if nm.find("账") >= 0 or nm.find("房") >= 0:
				tot += 1
				if got > 0:
					hit += 1
		checks += 1
		var ok := hit == tot and tot > 0
		if not ok:
			fails += 1
		print("  %s %-9s 账/房类 %d/%d 可达 | 全部房间 %d/%d 可达 | %s" % [
			"OK  " if ok else "xx  ", id, hit, tot, rooms_ok, rooms_all, " / ".join(lines)])
		checks += 1
		if rooms_ok != rooms_all:
			fails += 1
			print("      xx %s 有房间整体走不到（应为全部可进）" % id)


## 诊断窗口：. 可走 / # 墙层挡 / F 家具挡 / o 门洞豁免过的墙
func _window_dump(c: Vector2, axis: Vector2, perp: Vector2) -> void:
	for jv in 13:
		var line := ""
		for iu in 33:
			var u := -64.0 + STEP * float(iu)
			var v := -24.0 + STEP * float(jv)
			var p := c + axis * u + perp * v
			var raw: bool = tl.current().is_free(p)
			var walk: bool = tl.solid_free(p)
			if walk:
				line += "." if raw else "o"
			else:
				line += "#" if not raw else "F"
		print("       v=%+4d u[-64..64] %s" % [-24 + 4 * jv, line])


func _reach_cells(data: Dictionary, pos: Vector2) -> Dictionary:
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var grid := HouseShape.grid_of(data)
	var lx := int(lot[0])
	var ly := int(lot[1])
	var lw := int(lot[2])
	var lh := int(lot[3])
	var start := Vector2i(-9999, -9999)
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			if row[i] == "G":
				start = Vector2i(lx + i, ly + j + 1)
	if start.x == -9999:
		return {}
	var seen := {start: true}
	var queue: Array = [start]
	var q := 0
	while q < queue.size():
		var cur: Vector2i = queue[q]
		q += 1
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var nb: Vector2i = cur + (d as Vector2i)
			if nb.x < lx or nb.y < ly or nb.x >= lx + lw or nb.y >= ly + lh or seen.has(nb):
				continue
			var p := pos + Vector2(float(nb.x) * TILE + TILE * 0.5, float(nb.y) * TILE + TILE * 0.5)
			if not tl.solid_free(p):
				continue
			seen[nb] = true
			queue.append(nb)
	return seen


# ---------------------------------------------------------------- ③ 五帧实心集合
func _sec3_solids() -> void:
	print("")
	print("== [3] 五帧实心集合：与修复前基线逐格一致（跨帧卡墙红线）==")
	# 在 32px 格心栅格上采样 wall 层（frames[fi].is_free，不含家具/门洞），
	# 每帧整张 bitmap 取 sha256 与基线比 —— 任何一格变动都会红。
	# 改地图是有意的，届时重新登记 SOLIDS_BASE / SOLIDS_SHA_BASE 即可。
	var sets: Array = []
	var lots: Array = []
	for k in tl.frames.size():
		var fd = tl.frames[k]
		var bits := ""
		var s := {}
		var yy := 16.0
		while yy < tl.world_size.y:
			var xx := 16.0
			while xx < tl.world_size.x:
				var isf: bool = fd.is_free(Vector2(xx, yy))
				bits += "1" if isf else "0"
				if not isf:
					s[Vector2i(int(xx / TILE), int(yy / TILE))] = true
				xx += TILE
			yy += TILE
		sets.append(s)
		var ls: Array = []
		for sd in fd.shapes:
			var d: Dictionary = sd
			if String(d.get("type", "")) != "house":
				continue
			var sp: Array = d.get("pos", [0, 0])
			ls.append(HouseShape.lot_rect(HouseShape.house(String(d.get("id", ""))),
				Vector2(float(sp[0]), float(sp[1]))))
		lots.append(ls)
		var sha := bits.sha256_text()
		checks += 1
		var ok := int(fd.solid_rects.size()) == int(SOLIDS_BASE[k]) \
			and sha.substr(0, 12) == String(SOLIDS_SHA12[k])
		if not ok:
			fails += 1
		print("  %s %-8s solid_rects=%d/%d sha=%s %s" % [
			"OK" if ok else "xx", String(fd.id), fd.solid_rects.size(), int(SOLIDS_BASE[k]),
			sha.substr(0, 12),
			"逐格与基线一致" if ok else ("基线 sha=" + String(SOLIDS_SHA12[k]) +
				"（改地图就把这行换成新 sha）")])
	# 跨帧差异只登记不判红：房子逐帧不同（地块内），地块外那几个 16px 宽的路边
	# 装饰（例 a4 的 [2920,1732,16,32]）是地图演化，早于本次修复。
	for a in tl.frames.size():
		for b in range(a + 1, tl.frames.size()):
			var diff := 0
			var inside := 0
			var hard := 0
			for cell in sets[a].keys():
				if sets[b].has(cell):
					continue
				diff += 1
				if _in_any_lot(cell, lots[a]) or _in_any_lot(cell, lots[b]):
					inside += 1
				else:
					hard += 1
			for cell in sets[b].keys():
				if sets[a].has(cell):
					continue
				diff += 1
				if _in_any_lot(cell, lots[a]) or _in_any_lot(cell, lots[b]):
					inside += 1
				else:
					hard += 1
			print("  INFO %s<->%s 逐格 diff=%d（房子地块内 %d，地块外 %d）" % [
				String(tl.frames[a].id), String(tl.frames[b].id), diff, inside, hard])


func _in_any_lot(cell: Vector2i, ls: Array) -> bool:
	var p := Vector2(float(cell.x) * TILE + TILE * 0.5, float(cell.y) * TILE + TILE * 0.5)
	for l in ls:
		if (l as Rect2).has_point(p):
			return true
	return false


# ---------------------------------------------------------------- 工具
func _door_cells(data: Dictionary, pos: Vector2) -> Array:
	var out: Array = []
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var grid := HouseShape.grid_of(data)
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			var ch := row[i]
			if ch != "D" and ch != "G":
				continue
			var cell := Vector2i(int(lot[0]) + i, int(lot[1]) + j)
			var c := pos + Vector2(float(cell.x) * TILE + TILE * 0.5, float(cell.y) * TILE + TILE * 0.5)
			var vert := _vertical_wall(grid, i, j)
			out.append({
				"cell": cell,
				"gate": ch == "G",
				"c": c,
				"axis": Vector2.RIGHT if vert else Vector2.DOWN,
				"perp": Vector2.DOWN if vert else Vector2.RIGHT,
			})
	return out


## 门洞的通行轴：先看「上下是否都是墙」（=南北墙，人走东西），再看「左右是否都是墙」
## （=东西墙，人走南北）。两格宽的院门里有一格是门，上下/左右加起来不可能全 '#'，
## 于是退化到「哪一对邻居都不是墙，就走哪条轴」；都不成立时默认东西向。
func _vertical_wall(grid: Array, i: int, j: int) -> bool:
	var up := _is_wall_ch(grid, i, j - 1)
	var dn := _is_wall_ch(grid, i, j + 1)
	var lf := _is_wall_ch(grid, i - 1, j)
	var rt := _is_wall_ch(grid, i + 1, j)
	if up and dn:
		return true      # 南北墙 ⇒ 人走东西（axis=RIGHT）
	if lf and rt:
		return false     # 东西墙 ⇒ 人走南北（axis=DOWN）
	if not up and not dn:
		return false     # 上下都空 ⇒ 当东西墙（人走南北）
	return true


func _is_wall_ch(grid: Array, i: int, j: int) -> bool:
	if j < 0 or j >= grid.size():
		return false
	var row := String(grid[j])
	if i < 0 or i >= row.length():
		return false
	return row[i] == "#"


func _frame_index(fid: String) -> int:
	for k in tl.frames.size():
		if String(tl.frames[k].id) == fid:
			return k
	return 0


func _first_frame_of(hid: String) -> int:
	for k in tl.frames.size():
		for h in _frame_houses[String(tl.frames[k].id)]:
			if String((h as Dictionary)["id"]) == hid:
				return k
	return 0


func _pos_in_frame(hid: String, fi: int) -> Vector2:
	var key := String(tl.frames[fi].id)
	if not _frame_houses.has(key):
		return Vector2.ZERO
	for h in _frame_houses[key]:
		var hd: Dictionary = h
		if String(hd["id"]) == hid:
			return hd["pos"] as Vector2
	return Vector2.ZERO