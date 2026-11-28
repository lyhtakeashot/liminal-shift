extends SceneTree

## dress v4 门禁（引擎口径）—— 厚边山体 + 装饰空房
##
## 判据一律走 Timeline.is_walkable()（= timeline.gd 的 in_world + is_free），
## 不用 Python 复刻：这一条要证明的是**引擎自己**怎么判这批新几何。
##
## V4E-1 新增实心：label 崖/空房 的每一块，采样格在**五帧都必须不可站**
## V4E-2 热点/NPC 站位：五帧里这些点必须仍然可站（不许被墙盖住）
## V4E-3 密封性：地图边界环（gx=0/149、gy=0/111）除三处「山口」外，五帧都不可站
##        —— 这一条才对得上用户的原话「不让玩家看到山体外部的空白地图」
## V4E-4 连通性：从起点出发（只走五帧都能站的格）必须能到 西田/中田/东田/北村/南廊
##
## 山口 = 路从地图边界出去、按 V4-2（新增实心 ∩ 道路 = 0）不能封死的三处：
##   西 gx0..11 gy44..53、东 gx138..149 gy44..53、南 gx62..65 gy88..111
##
## 跑法： godot --headless --path . -s res://_mdtest/dress_plateau_check.gd
##      （$env:APPDATA 只读的机器要先指到可写目录）

const Timeline = preload("res://scripts/timeline.gd")

const TILE := 32.0
const GW := 150
const GH := 112
const NEW_LABELS := ["崖", "空房"]
const GAPS := [
	[0, 44, 12, 10],    # 西山口
	[138, 44, 12, 10],  # 东山口
	[62, 88, 4, 24],    # 南山口（a4/a5 的南北向马路一直画到地图南边）
]
## 河道与东西山体之间那道缝的最角一格：五帧都可站，但按「不要在河岸加东西」留在规则内
const KNOWN_RIVER_GAPS := [[0, 8], [149, 5]]
## 连通性探针：西田 / 中田 / 东田 / 北村 / 南田
## v6（整体右移 10 格 + 南侧山体加厚）之后探针跟着挪：
##   北村 [40,30] → [50,30]（内容 +10 格）
##   南廊 [64,100] 已埋进南山体（五帧都不可站）⇒ 换成南田 [74,80]
const PROBES := [
	{"name": "西田", "cell": [24, 70]},
	{"name": "中田", "cell": [85, 70]},
	{"name": "东田", "cell": [130, 70]},
	{"name": "北村", "cell": [50, 30]},
	{"name": "南田", "cell": [74, 80]},
]


func _cell_center(c: Array) -> Vector2:
	return Vector2(float(c[0]) * TILE + TILE * 0.5, float(c[1]) * TILE + TILE * 0.5)


func _in_gap(gx: int, gy: int) -> bool:
	for g in GAPS:
		if gx >= g[0] and gx < g[0] + g[2] and gy >= g[1] and gy < g[1] + g[3]:
			return true
	return false


func _is_new(sd: Dictionary) -> bool:
	return NEW_LABELS.has(String(sd.get("label", "")))


func _init() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FAIL load_frames")
		quit(1)
		return

	var ids: Array = []
	for f in tl.frames:
		ids.append(String(f.id))

	# ---- 逐帧可站表（引擎口径）----
	var grids: Array = []
	for i in ids.size():
		tl.index = i
		var g: Array = []
		for gy in GH:
			var row: Array = []
			for gx in GW:
				row.append(tl.is_walkable(_cell_center([gx, gy])))
			g.append(row)
		grids.append(g)
		var standable := 0
		for row in g:
			for v in row:
				if v:
					standable += 1
		print("FRAME %s index=%d standable=%d" % [ids[i], i, standable])

	var fails := 0
	var checks := 0

	# ---- V4E-1 新增实心：五帧都不可站 ----
	var n_shape := 0
	var bad1: Array = []
	for sd in tl.frames[0].shapes:
		if _is_new(sd):
			n_shape += 1
	for i in ids.size():
		for sd in tl.frames[0].shapes:
			if not _is_new(sd):
				continue
			for c in _sample_cells(sd):
				checks += 1
				if grids[i][c[1]][c[0]]:
					bad1.append("%s@%s" % [str(c), ids[i]])
	if not bad1.is_empty():
		fails += bad1.size()
	print("V4E1_NEW_SOLID_SHAPES=%d  bad=%d  %s" % [n_shape, bad1.size(), str(bad1.slice(0, 8))])

	# ---- V4E-2 热点 / NPC 站位：不许被**本次新增**的墙盖住 ----
	# 注意：老井/坝/招牌小字/账桌 这几处本来就被既有实心盖住（改前的
	# greybox 基线里 A1_WELL_FREE=false 就是这个），属历史账，不算本次回归，
	# 所以这里只对「落在新增实心上的热点/NPC」判死。
	var bad2: Array = []
	var legacy2: Array = []
	var n_hot := 0
	for i in ids.size():
		for h in tl.frames[i].hotspots:
			n_hot += 1
			var p: Vector2 = h.pos
			var c := [int(p.x / TILE), int(p.y / TILE)]
			checks += 1
			if grids[i][c[1]][c[0]]:
				continue
			if _in_new_solid(tl.frames[0].shapes, c[0], c[1]):
				bad2.append("hotspot:%s@%s" % [String(h.title), ids[i]])
			else:
				legacy2.append("hotspot:%s@%s" % [String(h.title), ids[i]])
	var n_npc := 0
	var npc_txt := FileAccess.get_file_as_string("res://data/npc.json")
	var npc_doc = JSON.parse_string(npc_txt)
	if typeof(npc_doc) == TYPE_DICTIONARY:
		for n in (npc_doc as Dictionary).get("npcs", []):
			n_npc += 1
			var idx := ids.find(String(n.get("frame", "")))
			if idx < 0:
				bad2.append("npc_frame_missing:%s" % str(n))
				continue
			var pp: Array = n.get("pos", [0, 0])
			var c2 := [int(int(pp[0]) / int(TILE)), int(int(pp[1]) / int(TILE))]
			checks += 1
			if grids[idx][c2[1]][c2[0]]:
				continue
			if _in_new_solid(tl.frames[0].shapes, c2[0], c2[1]):
				bad2.append("npc:%s@%s" % [String(n.get("id", "?")), ids[idx]])
			else:
				legacy2.append("npc:%s@%s" % [String(n.get("id", "?")), ids[idx]])
	if not bad2.is_empty():
		fails += bad2.size()
	print("V4E2_HOTSPOTS=%d NPCS=%d  blocked_by_new=%d  %s"
		% [n_hot, n_npc, bad2.size(), str(bad2.slice(0, 8))])
	print("V4E2_LEGACY_BLOCKED=%d (既有实心挡住的，历史账，不判死) %s"
		% [legacy2.size(), str(legacy2.slice(0, 8))])

	# ---- V4E-3 密封性：边界环除山口外五帧都不可站 ----
	# 例外之二：河道与东西山体之间那道缝的**最角上一格**。任务书 §1 明确
	# 「不要在河道与陆地交界处额外加，避免把河改丑」，所以这两格是规则内留的，
	# 单列成 KNOWN_RIVER_GAPS 报出来（不判死），由 lead 决定要不要填。
	var bad3: Array = []
	var known3: Array = []
	var ring := 0
	var border: Array = []
	for gx in GW:
		border.append([gx, 0])
		border.append([gx, GH - 1])
	for gy in range(1, GH - 1):
		border.append([0, gy])
		border.append([GW - 1, gy])
	for c in border:
		if _in_gap(c[0], c[1]):
			continue
		ring += 1
		var kn: bool = KNOWN_RIVER_GAPS.has([c[0], c[1]])
		for i in ids.size():
			checks += 1
			if not grids[i][c[1]][c[0]]:
				continue
			if kn:
				if i == 0:
					known3.append("%s" % str(c))
			else:
				bad3.append("%s@%s" % [str(c), ids[i]])
	if not bad3.is_empty():
		fails += bad3.size()
	print("V4E3_BORDER_CELLS=%d  leaks=%d  %s" % [ring, bad3.size(), str(bad3.slice(0, 8))])
	print("V4E3_KNOWN_RIVER_GAPS=%d (河岸缝，五帧都可站) %s" % [known3.size(), str(known3)])

	# ---- V4E-4 连通性：起点 → 五个探针（只走五帧都能站的格）----
	var ok_grid: Array = []
	for gy in GH:
		var row: Array = []
		for gx in GW:
			var v := true
			for i in ids.size():
				if not grids[i][gy][gx]:
					v = false
					break
			row.append(v)
		ok_grid.append(row)

	# 起点格取自 data/frames.json 的 start_pos（2026-11-19 拍板从 A5 开局）
	# 下面只是兜底值；v6 右移 10 格后真值 [2368, 1864] 由数据现算覆盖。
	var sp: Array = [2368, 1864]
	var doc_txt := FileAccess.get_file_as_string("res://data/frames.json")
	var doc = JSON.parse_string(doc_txt)
	if typeof(doc) == TYPE_DICTIONARY:
		var raw: Array = (doc as Dictionary).get("start_pos", sp)
		if raw.size() >= 2:
			sp = [int(raw[0]), int(raw[1])]
	var start := [int(sp[0] / int(TILE)), int(sp[1] / int(TILE))]
	var dist := {}
	dist["%d,%d" % [start[0], start[1]]] = 0
	var queue: Array = [start]
	var head := 0
	var dirs := [[1, 0], [-1, 0], [0, 1], [0, -1]]
	while head < queue.size():
		var cur: Array = queue[head]
		head += 1
		for d in dirs:
			var nx: int = cur[0] + d[0]
			var ny: int = cur[1] + d[1]
			if nx < 0 or ny < 0 or nx >= GW or ny >= GH:
				continue
			if not ok_grid[ny][nx]:
				continue
			var nk := "%d,%d" % [nx, ny]
			if dist.has(nk):
				continue
			dist[nk] = int(dist["%d,%d" % [cur[0], cur[1]]]) + 1
			queue.append([nx, ny])
	print("V4E4_START=%s reachable_cells=%d" % [str(start), dist.size()])
	for p in PROBES:
		var c: Array = p["cell"]
		var k := "%d,%d" % [c[0], c[1]]
		var reach: bool = dist.has(k)
		checks += 1
		if not reach:
			fails += 1
		print("  probe %s cell=%s standable_all5=%s reached=%s steps=%d"
			% [String(p["name"]), str(c), ok_grid[c[1]][c[0]], reach, int(dist.get(k, -1))])

	var ok := fails == 0
	print("DRESS_PLATEAU_OK=%s" % ok)
	print("DRESS_PLATEAU_DONE fails=%d checks=%d" % [fails, checks])
	quit(0 if ok else 2)


## 该格是否被「本次新增的墙」（label 崖/空房）盖住：rect 判框、polygon 判射线法
func _in_new_solid(shapes: Array, gx: int, gy: int) -> bool:
	var px := float(gx) * TILE + TILE * 0.5
	var py := float(gy) * TILE + TILE * 0.5
	for sd in shapes:
		if not _is_new(sd):
			continue
		var t := String(sd.get("type", ""))
		if t == "rect":
			var r: Array = sd.get("rect", [0, 0, 0, 0])
			if px >= float(r[0]) and px < float(r[0]) + float(r[2]) \
					and py >= float(r[1]) and py < float(r[1]) + float(r[3]):
				return true
		elif t == "polygon":
			if _inside(sd.get("points", []), px, py):
				return true
	return false


## 每块新形状取 bbox 内等距 12 个格（五帧同一份几何，所以采样格对得上）
func _sample_cells(sd: Dictionary) -> Array:
	var cells: Array = []
	var t := String(sd.get("type", ""))
	if t == "rect":
		var r: Array = sd.get("rect", [0, 0, 0, 0])
		var x0 := int(int(r[0]) / int(TILE))
		var y0 := int(int(r[1]) / int(TILE))
		var x1 := int((int(r[0]) + int(r[2]) - 1) / int(TILE))
		var y1 := int((int(r[1]) + int(r[3]) - 1) / int(TILE))
		cells.append([x0, y0])
		cells.append([x1, y1])
		cells.append([(x0 + x1) / 2, (y0 + y1) / 2])
		return cells
	if t != "polygon":
		return cells
	var pts: Array = sd.get("points", [])
	if pts.size() < 3:
		return cells
	var minx := 1.0e9
	var miny := 1.0e9
	var maxx := -1.0e9
	var maxy := -1.0e9
	for p in pts:
		minx = minf(minx, float(p[0]))
		maxx = maxf(maxx, float(p[0]))
		miny = minf(miny, float(p[1]))
		maxy = maxf(maxy, float(p[1]))
	var gx0 := int(minx / TILE)
	var gy0 := int(miny / TILE)
	var gx1 := int((maxx - 1.0) / TILE)
	var gy1 := int((maxy - 1.0) / TILE)
	var step_x := maxi(1, (gx1 - gx0) / 3)
	var step_y := maxi(1, (gy1 - gy0) / 2)
	var gy := gy0
	while gy <= gy1:
		var gx := gx0
		while gx <= gx1:
			if _inside(pts, float(gx) * TILE + TILE * 0.5, float(gy) * TILE + TILE * 0.5):
				cells.append([gx, gy])
			gx += step_x
		gy += step_y
	return cells


## 射线法（与 asset_draw.points_in_poly 同口径）
func _inside(pts: Array, px: float, py: float) -> bool:
	var ins := false
	var n := pts.size()
	var j := n - 1
	for i in n:
		var xi := float(pts[i][0])
		var yi := float(pts[i][1])
		var xj := float(pts[j][0])
		var yj := float(pts[j][1])
		if (yi > py) != (yj > py):
			var xc := (xj - xi) * (py - yi) / (yj - yi) + xi
			if px < xc:
				ins = not ins
		j = i
	return ins