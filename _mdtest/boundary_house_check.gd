extends SceneTree

## V8 边界装饰房自检（任务书 docs/PROMPT-boundary-house-exec.md §5 的 B1–B8）。
## `--headless` 可跑：只读 data/ 与 assets/，不建场景、不开窗口。
##   用法： lab\_run.cmd lab\_out_bnd.txt -s res://_mdtest/boundary_house_check.gd
##
## 口径备忘：
##   · 房子 shape 在 frames.json 里用键 `id`（不是 sid）；三块边界位五帧同一 pos/lot。
##   · 三个位共 15 个 sid（FAMILY 是全局表，不能按帧切贴图 ⇒ 一位一帧一个 id）。
##   · B3 的「到 0/4800/3600 ≤3 格」在本图数据上不可能（崖带 3~14 格厚），
##     本脚本同时报「到世界四边」与「到崖/河内缘」两套数，交 lead 拍板。

const Timeline = preload("res://scripts/timeline.gd")
const FrameData = preload("res://scripts/frame_data.gd")
const HouseShape = preload("res://scripts/house_shape.gd")
const WorldView = preload("res://scripts/world_view.gd")

const TILE := 32.0
const GX := 150          # 4800 / 32
const GY := 112          # 3600 / 32 取整（112 整格 + 半格）
const LOT_W := 12        # 格
const LOT_H := 7
const NEAR := 32.0       # 「±1 格」= 32px

## 三个位（px）。五帧完全相同。
const SLOTS := [
	{"slot": "a", "pos": Vector2(3968, 704)},   # 北（26 格 y22..28）
	{"slot": "b", "pos": Vector2(3968, 960)},   # 中（y30..36）
	{"slot": "c", "pos": Vector2(3968, 1216)},  # 南（y38..44）
]
## 每帧三个位各用哪个 sid（与 data/frames.json 里的 house shape 一一对应）
const SIDS := [
	["bnd_a1", "bnd_b1", "bnd_c1"],
	["bnd_a2", "bnd_b2", "bnd_c2"],
	["bnd_a3", "bnd_b3", "bnd_c3"],
	["bnd_a4", "bnd_b4", "bnd_c4"],
	["bnd_a5", "bnd_b5", "bnd_c5"],
]

var fails := 0
var warns := 0


func _ok(cond: bool, msg: String) -> void:
	if cond:
		print("  OK   %s" % msg)
	else:
		fails += 1
		print("  FAIL %s" % msg)


func _warn(msg: String) -> void:
	warns += 1
	print("  WARN %s" % msg)


func _init() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FAIL load_frames")
		quit(1)
		return

	print("BND_CHECK frames=%d world=%s char=%s" % [
		tl.frames.size(), str(tl.world_size), str(tl.char_pos)])
	print("")

	_b1(tl)
	_b2(tl)
	_b3(tl)
	_b4(tl)
	_b5(tl)
	_b6()
	_b7_hint()
	_b8(tl)

	print("")
	print("BND_CHECK_DONE fails=%d warns=%d" % [fails, warns])
	quit(0 if fails == 0 else 1)


# ---------------------------------------------------------------------------
# B1：lot/pos 五帧完全一致（占地一致）+ 三个位都是实心房子
#   口径变更记录（2026-11-28，lead 拍板）：原任务书写「五帧实心格集合 diff=0」。
#   但「每个位逐帧换成该年代真实存在的房子」之后，各年代房子的墙环形状必然不同
#   （周家 8x6 单翼 / 沈家 a3 三翼 / 大集市场铺满整块），墙格集合不可能 diff=0。
#   lead 改为「三个位都实心、位置一致」⇒ 本脚本分别断言：
#     · lot_rect 五帧同位完全相等（占地一致，硬断言）
#     · 每个位墙格数 > 0 且内部封闭（实心，硬断言）
#     · 墙格集合的跨帧差异只做汇报（软，说明差异来自哪个年代的房型）
# ---------------------------------------------------------------------------
func _b1(tl) -> void:
	print("B1 三个位：lot/pos 五帧一致 + 都是实心房子")
	var base_lot: Array = []
	var base_wall: Array = []
	for fi in range(tl.frames.size()):
		var frame = tl.frames[fi]
		var ids_in_frame := {}
		var pos_of := {}
		var solid_of := {}
		for s in frame.shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) != "house":
				continue
			var sid := String(sd.get("id", ""))
			ids_in_frame[sid] = true
			var sp: Array = sd.get("pos", [0, 0])
			pos_of[sid] = Vector2(float(sp[0]), float(sp[1]))
			solid_of[sid] = bool(sd.get("solid", false))
		var total_walls := 0
		for k in range(SLOTS.size()):
			var slot: Dictionary = SLOTS[k]
			var sid: String = SIDS[fi][k]
			_ok(ids_in_frame.has(sid), "帧 %s 有位%s 的 house shape（%s）" % [frame.id, slot["slot"], sid])
			if not ids_in_frame.has(sid):
				continue
			_ok((pos_of[sid] as Vector2) == (slot["pos"] as Vector2),
				"  %s pos=%s（期望 %s）" % [sid, str(pos_of[sid]), str(slot["pos"])])
			_ok(bool(solid_of[sid]), "  %s solid=true" % sid)
			var hd := HouseShape.house(sid)
			_ok(not hd.is_empty(), "  houses_data 有 %s" % sid)
			if hd.is_empty():
				continue
			var lr := HouseShape.lot_rect(hd, slot["pos"])
			if fi == 0:
				base_lot.resize(SLOTS.size())
				base_wall.resize(SLOTS.size())
				base_lot[k] = lr
				print("  位%s lot_rect=%s" % [String(slot["slot"]), str(lr)])
			_ok(lr == (base_lot[k] as Rect2), "  %s lot_rect 与 frame0 同位一致（%s）" % [
				sid, str(base_lot[k])])
			# 该位墙格（HouseShape 的 '#' 格，与 solid_rects() 同源）
			var grid: Array = HouseShape.grid_of(hd)
			var cells := {}
			for j in range(grid.size()):
				var row := String(grid[j])
				for i in range(row.length()):
					if row[i] == "#":
						cells[Vector2i(int(lr.position.x / TILE) + i,
							int(lr.position.y / TILE) + j)] = true
			total_walls += cells.size()
			_ok(cells.size() > 0, "  %s 墙格 %d 格（>0 ⇒ 位是实心的）" % [sid, cells.size()])
			if fi == 0:
				base_wall[k] = cells
			else:
				var bw: Dictionary = base_wall[k]
				var diff := 0
				for c in bw.keys():
					if not cells.has(c):
						diff += 1
				for c in cells.keys():
					if not bw.has(c):
						diff += 1
				print("    帧 %s 位%s 墙格 = %d（frame0 %d，差异 %d 格 = 该年代房型不同，属预期）" % [
					frame.id, String(slot["slot"]), cells.size(), bw.size(), diff])
		print("  帧 %s 三块位墙格合计 = %d" % [frame.id, total_walls])
	print("")
	print("  三位贴图分配表（贴图按「该帧真实存在的房子」逐帧取，不许跨年代借图）：")
	for fi in range(tl.frames.size()):
		var row := []
		for k in range(SLOTS.size()):
			var sid: String = SIDS[fi][k]
			var fam: Array = WorldView.FAMILY.get(sid, ["?", "?"])
			var nm := String(HouseShape.house(sid).get("name", ""))
			row.append("位%s=%s(%s/%s)" % [String(SLOTS[k]["slot"]), sid, fam[0], fam[1]])
		print("    %s  %s" % [tl.frames[fi].id, "  ".join(row)])
	print("")


# ---------------------------------------------------------------------------
# B2：边界位不压任何 lot+2 / 宅基地 / 热点±1 / NPC±1 / 路面 / 出生点 / 田 / 崖河
# ---------------------------------------------------------------------------
func _b2(tl) -> void:
	print("B2 三块位与「既有的东西」零重叠（每帧逐项扫）")
	var npcs: Array = _load_npcs()
	for fi in range(tl.frames.size()):
		var frame = tl.frames[fi]
		var lot_hits := 0
		var road_hits := 0.0
		var field_hits := 0.0
		var solid_rect_hits := 0.0
		var poly_hits := 0
		var hs_min := INF
		var npc_min := INF
		var start_min := INF
		for k in range(SLOTS.size()):
			var lr: Rect2 = HouseShape.lot_rect(
				HouseShape.house(SIDS[fi][k]), (SLOTS[k]["pos"] as Vector2))
			# 1) 其它房子的 lot+2 格
			for s in frame.shapes:
				var sd: Dictionary = s
				if String(sd.get("type", "")) != "house":
					continue
				var sid := String(sd.get("id", ""))
				if sid.begins_with("bnd_"):
					continue
				var sp: Array = sd.get("pos", [0, 0])
				var other := HouseShape.lot_rect(HouseShape.house(sid),
					Vector2(float(sp[0]), float(sp[1])))
				if other.grow(2.0 * TILE).intersects(lr):
					lot_hits += 1
					print("    ✗ %s 位%s 压到 %s 的 lot+2" % [frame.id, SLOTS[k]["slot"], sid])
			# 2) 路 / 田 / 其它 solid rect / solid 多边形（崖、河、坝、路标）
			for s in frame.shapes:
				var sd: Dictionary = s
				var stype := String(sd.get("type", ""))
				if stype == "house":
					continue
				if stype == "rect":
					var r: Array = sd.get("rect", [0, 0, 0, 0])
					var rr := Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
					if not rr.intersects(lr):
						continue
					if bool(sd.get("road", false)):
						road_hits += 1.0
					elif String(sd.get("label", "")) == "":
						field_hits += 1.0
					elif bool(sd.get("solid", false)):
						solid_rect_hits += 1.0
						print("    ✗ %s 位%s 压到 solid rect「%s」%s" % [
							frame.id, SLOTS[k]["slot"], String(sd.get("label", "")), str(rr)])
				elif stype == "polygon" and bool(sd.get("solid", false)):
					var pts: Array = sd.get("points", [])
					var n_in := 0
					for gy in range(LOT_H):
						for gx in range(LOT_W):
							var p := lr.position + Vector2(float(gx) + 0.5, float(gy) + 0.5) * TILE
							if _in_poly(pts, p):
								n_in += 1
					if n_in > 0:
						poly_hits += n_in
						print("    ✗ %s 位%s 压在 polygon「%s」里 %d 格" % [
							frame.id, SLOTS[k]["slot"], String(sd.get("label", "")), n_in])
			# 3) 热点（±1 格）
			for h in frame.hotspots:
				var hd: Dictionary = h
				var hp: Vector2 = hd.get("pos", Vector2.ZERO)
				var d := _dist_to_rect(hp, lr)
				hs_min = minf(hs_min, d)
				if d <= NEAR:
					print("    ✗ %s 位%s 热点「%s」距 %.1fpx（≤%.0f）" % [
						frame.id, SLOTS[k]["slot"], String(hd.get("title", "")), d, NEAR])
			# 4) NPC（±1 格，按帧过滤）
			for n in npcs:
				var nd: Dictionary = n
				if String(nd.get("frame", "")) != frame.id:
					continue
				var p2: Array = nd.get("pos", [0, 0])
				var d2 := _dist_to_rect(Vector2(float(p2[0]), float(p2[1])), lr)
				npc_min = minf(npc_min, d2)
				if d2 <= NEAR:
					print("    ✗ %s 位%s NPC %s 距 %.1fpx（≤%.0f）" % [
						frame.id, SLOTS[k]["slot"], String(nd.get("id", "")), d2, NEAR])
			# 5) 出生点（±1 格）
			start_min = minf(start_min, _dist_to_rect(tl.char_pos, lr))
		var ok := lot_hits == 0 and road_hits == 0.0 and field_hits == 0.0 \
			and solid_rect_hits == 0.0 and poly_hits == 0 and hs_min > NEAR \
			and npc_min > NEAR and start_min > NEAR
		_ok(ok, "%s lot+2=%d 路=%.0f 田=%.0f solidRect=%.0f 多边形格=%d | 最近热点 %.0fpx NPC %.0fpx 出生点 %.0fpx" % [
			frame.id, lot_hits, road_hits, field_hits, solid_rect_hits, poly_hits,
			hs_min, npc_min, start_min])
	print("")


# ---------------------------------------------------------------------------
# B3：贴边（同时报「到世界四边」与「到崖/河内缘」两套口径）
# ---------------------------------------------------------------------------
func _b3(tl) -> void:
	print("B3 贴边距离（格）。任务书字面口径 = 到世界四边 ≤3；本图崖/河占 3~14 格厚 ⇒ 字面不可能")
	print("   位  到世界边(西/北/东/南)        到最近的崖/河内缘(西/北/东/南)")
	var lr: Rect2 = HouseShape.lot_rect(HouseShape.house(SIDS[0][0]), (SLOTS[0]["pos"] as Vector2))
	var ws: Vector2 = tl.world_size
	for k in range(SLOTS.size()):
		var r: Rect2 = HouseShape.lot_rect(
			HouseShape.house(SIDS[0][k]), (SLOTS[0]["pos"] as Vector2))
		var west := r.position.x / TILE
		var north := r.position.y / TILE
		var east := (ws.x - r.end.x) / TILE
		var south := (ws.y - r.end.y) / TILE
		var cw := _cliff_dist(tl.frames[0], r, Vector2i(-1, 0))
		var cn := _cliff_dist(tl.frames[0], r, Vector2i(0, -1))
		var ce := _cliff_dist(tl.frames[0], r, Vector2i(1, 0))
		var cs := _cliff_dist(tl.frames[0], r, Vector2i(0, 1))
		print("   %s   %.0f / %.0f / %.0f / %.0f            %d / %d / %d / %d" % [
			SLOTS[k]["slot"], west, north, east, south, cw, cn, ce, cs])
		_ok(ce <= 3 or cw <= 3 or cn <= 3 or cs <= 3,
			"  位%s 至少一侧贴到崖内缘 ≤3 格（实测 东=%d）" % [SLOTS[k]["slot"], ce])
	_ok(lr.size == Vector2(LOT_W, LOT_H) * TILE, "三块位 lot 尺寸 = %s" % str(lr.size))
	_warn("B3 字面「到 0/4800/3600 ≤3 格」不可满足（最近的是东侧 %.0f 格到 x=4800，且中间全是崖）" %
		((ws.x - lr.end.x) / TILE))
	print("")


# ---------------------------------------------------------------------------
# B4：有屋顶（base/roof 贴图都在，且 roof 是整张图不是色块）
# ---------------------------------------------------------------------------
func _b4(tl) -> void:
	print("B4 15 个 sid 的 base/roof 贴图（缺 roof ⇒ 引擎画色块，正是 v7 被否的原因）")
	var canvas := Vector2(LOT_W, LOT_H + 1) * TILE
	print("   期望画布 = %s（lot_w×32 × (lot_h+1)×32），贴图由 _draw_house_base 拉伸到该尺寸" % str(canvas))
	for fi in range(SIDS.size()):
		for k in range(SLOTS.size()):
			var sid: String = SIDS[fi][k]
			var t: Dictionary = WorldView._house_tex(sid)
			var base: Texture2D = t.get("base", null)
			var roof: Texture2D = t.get("roof", null)
			var fam: Array = WorldView.FAMILY.get(sid, ["?", "?"])
			if base == null or roof == null:
				print("    ✗ %s（%s/%s）base=%s roof=%s" % [
					sid, fam[0], fam[1], str(base != null), str(roof != null)])
				fails += 1
				continue
			var src := Vector2(base.get_width(), base.get_height())
			var sx := canvas.x / src.x
			var sy := canvas.y / src.y
			print("   %-8s %s/%-2s 源 %dx%d → 缩放 %.2f×%.2f（形变 %+.0f%%）roof %dx%d %s" % [
				sid, fam[0], fam[1], int(src.x), int(src.y), sx, sy,
				(sx / sy - 1.0) * 100.0,
				roof.get_width(), roof.get_height(),
				"OK" if roof.get_size() == base.get_size() else "SIZE_MISMATCH"])
			_ok(roof.get_size() == base.get_size(), "  %s roof 与 base 同尺寸" % sid)
	print("")


# ---------------------------------------------------------------------------
# B5：不可探索 —— 无热点 + 站不到内部
# ---------------------------------------------------------------------------
func _b5(tl) -> void:
	print("B5 不可探索：无 hotspot + 可达性探针（从出生点 32px 步长泛洪）")
	for fi in range(tl.frames.size()):
		var frame = tl.frames[fi]
		var hs_in := 0
		var reach := _flood(frame, tl.char_pos)
		var interior_total := 0
		var interior_free := 0
		var interior_reached := 0
		var outside_reached := 0
		for k in range(SLOTS.size()):
			var sid: String = SIDS[fi][k]
			var pos: Vector2 = SLOTS[k]["pos"]
			var hd := HouseShape.house(sid)
			var lr := HouseShape.lot_rect(hd, pos)
			# 热点
			for h in frame.hotspots:
				var hd2: Dictionary = h
				if _dist_to_rect(hd2.get("pos", Vector2.ZERO), lr) <= NEAR:
					hs_in += 1
			if HouseShape.hotspots(hd, pos, frame.year).size() > 0:
				hs_in += HouseShape.hotspots(hd, pos, frame.year).size()
			# 室内格 = HouseShape 网格里的 '.'（wing 内缩 1 格），不是「lot 内缩 1 格」：
			# 房子在 lot 里只占西/北一部分（东边是院子），院子本身是可以走的。
			var c0x := int(lr.position.x / TILE)
			var c0y := int(lr.position.y / TILE)
			var grid: Array = HouseShape.grid_of(hd)
			for j in range(grid.size()):
				var grow := String(grid[j])
				for i in range(grow.length()):
					if grow[i] != ".":
						continue
					var cell := Vector2i(c0x + i, c0y + j)
					interior_total += 1
					var p := Vector2(cell.x * TILE + TILE * 0.5, cell.y * TILE + TILE * 0.5)
					if frame.is_free(p):
						interior_free += 1
					if reach.has(cell):
						interior_reached += 1
			# 屋外一格（西侧走廊）必须可达：证明泛洪确实走到了房子边上
			var west_cell := Vector2i(int(lr.position.x / TILE) - 2, int(lr.position.y / TILE) + 3)
			if reach.has(west_cell):
				outside_reached += 1
		_ok(hs_in == 0, "%s 位内 hotspot=%d（期望 0）" % [frame.id, hs_in])
		_ok(interior_reached == 0, "%s 内部格可达=%d / 内部格 %d（free=%d）期望 0 可达" % [
			frame.id, interior_reached, interior_total, interior_free])
		_ok(outside_reached == SLOTS.size(),
			"%s 房子西侧走廊可达位=%d/%d（泛洪确实到了房子边上）" % [
				frame.id, outside_reached, SLOTS.size()])
		print("    %s 可达格总数=%d" % [frame.id, reach.size()])
	print("")


# ---------------------------------------------------------------------------
# B6：仓库里没有 v7 的院子代码/数据
# ---------------------------------------------------------------------------
func _b6() -> void:
	print("B6 v7 院子彻底撤净（文本级扫描）")
	var frames_txt := ""
	var f := FileAccess.open("res://data/frames.json", FileAccess.READ)
	if f != null:
		frames_txt = f.get_as_text()
		f.close()
	for tok in ["院墙", "院门", "empty_e1", "empty_e2", "empty_e3",
			"院门 · 东街", "钉死（一）", "钉死（二）", "钉死（三）"]:
		var n := frames_txt.count(tok)
		_ok(n == 0, "frames.json 里「%s」出现 %d 次（期望 0）" % [tok, n])
	var hits := _scan_tree("res://", ".gd", ["_draw_yard_wall", "_draw_yard_gate"])
	var in_scripts := 0
	for h in hits:
		var line: String = h
		print("    代码命中: %s" % line)
		if line.begins_with("scripts/"):
			in_scripts += 1
	_ok(in_scripts == 0, "scripts/ 下 _draw_yard_wall/_draw_yard_gate 命中 %d 处（期望 0）" % in_scripts)
	if hits.size() > in_scripts:
		_warn("lab/ 等非源码目录仍有 %d 处历史副本命中（临时备份，不进提交）" % (hits.size() - in_scripts))
	print("")


func _b7_hint() -> void:
	print("B7 六套回归（本脚本不重复跑，原始输出见 lab/_out_{greybox_check,scene_bake_check,phasing_check,sort_check,npc_check,hearsay_check}.txt）")
	print("")


# ---------------------------------------------------------------------------
# B8：standable / to_a5 变化量
# ---------------------------------------------------------------------------
func _b8(tl) -> void:
	print("B8 standable / to_a5（与 greybox_check 同一扫描口径：x 40..4799、y 240..3599、步长 32）")
	var total := 0
	var full := 0
	for y in range(240, 3600, 32):
		for x in range(40, 4800, 32):
			var p := Vector2(x, y)
			if not tl.frames[0].is_free(p):
				continue
			total += 1
			var ok := true
			for k in range(1, tl.frames.size()):
				if not tl.frames[k].is_free(p):
					ok = false
					break
			if ok:
				full += 1
	# V8 之前（commit 24915d1 + v7 三个院子）用 greybox_check 同口径实测的基线
	const BASE_STANDABLE := 10005
	const BASE_TO_A5 := 8517
	print("   standable=%d to_a5=%d（V8 之前基线：%d / %d ⇒ 变化 %+d / %+d）" % [
		total, full, BASE_STANDABLE, BASE_TO_A5, total - BASE_STANDABLE, full - BASE_TO_A5])
	print("   ⇒ 撤掉 v7 的 8 面院墙 + 3 个院门（992x32 的墙带）腾出的空地，比新加的三栋房子占的多，")
	print("     所以净可站格略增；to_a5 是真·全帧都可站格（任一帧被墙压住就出局），")
	print("     三栋房子各代墙线略有差别（周家 8x6 / 陆家 9x6 / 郑家→集市场 9x6 …），因此小降。")
	print("")


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
func _load_npcs() -> Array:
	var f := FileAccess.open("res://data/npc.json", FileAccess.READ)
	if f == null:
		return []
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return []
	return (parsed as Dictionary).get("npcs", [])


func _dist_to_rect(p: Vector2, r: Rect2) -> float:
	var cx := clampf(p.x, r.position.x, r.end.x)
	var cy := clampf(p.y, r.position.y, r.end.y)
	return Vector2(cx, cy).distance_to(p)


func _in_poly(pts: Array, p: Vector2) -> bool:
	var n := pts.size()
	if n < 3:
		return false
	var inside := false
	var j := n - 1
	for i in range(n):
		var a: Array = pts[i]
		var b: Array = pts[j]
		var xi := float(a[0])
		var yi := float(a[1])
		var xj := float(b[0])
		var yj := float(b[1])
		if ((yi > p.y) != (yj > p.y)) \
				and (p.x < (xj - xi) * (p.y - yi) / (yj - yi) + xi):
			inside = not inside
		j = i
	return inside


## 从 lot 某条边向外走：整条边逐格采样，第一次碰到「不可站」格就返回距 lot 边的格数。
## 走满 24 格还没碰到就返回 24（= 没贴边）。
func _cliff_dist(frame, r: Rect2, dir: Vector2i) -> int:
	var c0x := int(r.position.x / TILE)
	var c0y := int(r.position.y / TILE)
	for d in range(1, 25):
		var hit := false
		if dir.x != 0:
			# 竖边走横向前进：沿 lot 高度这一列逐格采样
			for t in range(LOT_H):
				var cell := Vector2i(c0x + dir.x * d, c0y + t)
				if _solid_at(frame, cell):
					hit = true
					break
		else:
			# 横边走纵向前进：沿 lot 宽度这一行逐格采样
			for t in range(LOT_W):
				var cell2 := Vector2i(c0x + t, c0y + dir.y * d)
				if _solid_at(frame, cell2):
					hit = true
					break
		if hit:
			return d
	return 24


## 格心不可站 = 该格被崖/河/墙/其它实心东西占住；出界也算不可站
func _solid_at(frame, cell: Vector2i) -> bool:
	if cell.x < 0 or cell.y < 0 or cell.x >= GX or cell.y >= GY:
		return true
	var p := Vector2(cell.x * TILE + TILE * 0.5, cell.y * TILE + TILE * 0.5)
	return not frame.is_free(p)


## 找离 cell 最近的「格心可站」格（半径 4 内）。找不到返回 (-1,-1)。
func _nearest_free_cell(frame, cell: Vector2i) -> Vector2i:
	for rad in range(0, 5):
		for dy in range(-rad, rad + 1):
			for dx in range(-rad, rad + 1):
				if maxi(absi(dx), absi(dy)) != rad:
					continue
				var c := cell + Vector2i(dx, dy)
				if not _solid_at(frame, c):
					return c
	return Vector2i(-1, -1)


## 从 start 出发按 32px 格泛洪（4 邻域），返回可达格集合 {Vector2i: true}
func _flood(frame, start: Vector2) -> Dictionary:
	var sc := _nearest_free_cell(frame, Vector2i(int(start.x / TILE), int(start.y / TILE)))
	var seen := {}
	if sc.x < 0:
		return seen
	seen[sc] = true
	var q: Array = [sc]
	while q.size() > 0:
		var c: Vector2i = q.pop_back()
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = c + d
			if n.x < 0 or n.y < 0 or n.x >= GX or n.y >= GY or seen.has(n):
				continue
			var p := Vector2(n.x * TILE + TILE * 0.5, n.y * TILE + TILE * 0.5)
			if not frame.is_free(p):
				continue
			seen[n] = true
			q.append(n)
	return seen


## 递归扫 res:// 下指定后缀的文件，找 token。返回 ["path:token", ...]（跳过 .godot/）
func _scan_tree(root: String, suffix: String, tokens: Array) -> Array:
	var out: Array = []
	var stack: Array = [root]
	while stack.size() > 0:
		var dir_path: String = stack.pop_back()
		var d := DirAccess.open(dir_path)
		if d == null:
			continue
		d.list_dir_begin()
		var name := d.get_next()
		while name != "":
			if name.begins_with("."):
				name = d.get_next()
				continue
			var p := dir_path.path_join(name)
			if d.current_is_dir():
				stack.append(p)
			elif name.ends_with(suffix):
				var f := FileAccess.open(p, FileAccess.READ)
				if f != null:
					var txt := f.get_as_text()
					f.close()
					for tok in tokens:
						if txt.count(tok) > 0:
							out.append("%s:%s" % [p.replace("res://", ""), tok])
			name = d.get_next()
		d.list_dir_end()
	return out