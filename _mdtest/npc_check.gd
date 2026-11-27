extends SceneTree

## N2 · NPC 自检（门禁 G1 / G2）
## 运行：
##   godot --headless --path . -s res://_mdtest/npc_check.gd
## 约束：本脚本自己 new FrameData() + setup()，**不依赖场景树里有没有 main**。
##
## G1（站位合法性）：五帧各有 NPC（a2_1951 是 4 个，其余 2 个）、坐标是 32 的倍数、
##    不与任何 solid_rect 相交（半径 14 的圆，与 FrameData.CHAR_RADIUS 同口径 = 人站得下）、
##    六个 id 全部出现过、facing 只有 left/right。
## G2（进得了前景层）：每帧至少 1 个 NPC 的 sort_y 小于该帧某条 kind=="walls" 的 sort_y
##    ⇒ 那行墙排在 NPC 之后画，会盖住 NPC（= 被房屋正确遮挡），而不是 NPC 浮在所有东西顶上。

const NpcData = preload("res://scripts/npc.gd")
const FrameData = preload("res://scripts/frame_data.gd")
const WorldView = preload("res://scripts/world_view.gd")
const Player = preload("res://scripts/player.gd")

const FRAMES_PATH := "res://data/frames.json"
const RADIUS := 14.0
## 每帧人数（2026-11-27 总策划按配音卡场景表更正：1951 帧两组人）
const EXPECT := {
	"a1_1926": 2, "a2_1951": 4, "a3_1976": 2, "a4_2001": 2, "a5_2026": 2,
}

var fails := 0


func _ok(cond: bool, label: String) -> void:
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _init() -> void:
	call_deferred("_run")


func _read_json(path: String) -> Variant:
	if not FileAccess.file_exists(path):
		push_error("missing " + path)
		return null
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("cannot open " + path)
		return null
	var txt := f.get_as_text()
	f.close()
	return JSON.parse_string(txt)


## 圆（半径 r）与矩形是否相交 —— 与 frame_data.gd 的「人是一根 28x28 的柱子」等价。
func _circle_hits(c: Vector2, r: Rect2, radius: float) -> bool:
	var closest := Vector2(
		clampf(c.x, r.position.x, r.end.x),
		clampf(c.y, r.position.y, r.end.y))
	return c.distance_to(closest) < radius


func _run() -> void:
	var doc: Variant = _read_json(FRAMES_PATH)
	if typeof(doc) != TYPE_DICTIONARY:
		print("NPC_CHECK_DONE fails=1 (frames.json unreadable)")
		quit(1)
		return
	var frames_by_id := {}
	for f in (doc as Dictionary)["frames"]:
		frames_by_id[String((f as Dictionary)["id"])] = f

	# ---------------- 读表 ----------------
	var all: Array = NpcData.load_all()
	var by_frame := {}
	for np in all:
		var npd: Dictionary = np
		var fid := String(npd["frame"])
		if not by_frame.has(fid):
			by_frame[fid] = []
		by_frame[fid].append(npd)

	_ok(all.size() == 12, "npc.json entries == 12 (got %d)" % all.size())
	var seen_ids := {}
	for np in all:
		seen_ids[String((np as Dictionary)["id"])] = true
	var want_ids: Array = NpcData.ids()
	_ok(seen_ids.size() == want_ids.size(),
		"six distinct ids present (got %d)" % seen_ids.size())
	for wid in want_ids:
		_ok(seen_ids.has(wid), "id used: " + String(wid))

	# ---------------- G1 ----------------
	print("-- G1 placement --")
	var wv := WorldView.new()
	root.add_child(wv)   # 触发 _ready() -> 按帧分桶
	var g2_frames := 0
	for fid in EXPECT.keys():
		var key := String(fid)
		var need := int(EXPECT[key])
		var lst: Array = by_frame.get(key, [])
		_ok(lst.size() == need, "G1 %s npc count == %d (got %d)" % [key, need, lst.size()])
		if lst.is_empty():
			continue
		if not frames_by_id.has(key):
			_ok(false, "G1 %s frame exists in frames.json" % key)
			continue
		var fd := FrameData.new()
		fd.setup(frames_by_id[key])
		wv.show_frame(fd, false)

		# --- 坐标是 32 的倍数 ---
		var greedy_ok := true
		for np in lst:
			var p: Vector2 = (np as Dictionary)["pos"]
			if int(p.x) % 32 != 0 or int(p.y) % 32 != 0:
				greedy_ok = false
				print("  BAD_GRID %s %s pos=(%d,%d)" % [key, String((np as Dictionary)["id"]), int(p.x), int(p.y)])
		_ok(greedy_ok, "G1 %s all pos are multiples of 32" % key)

		# --- 不压在 solid_rects 上 ---
		var clear_ok := true
		for np in lst:
			var p2: Vector2 = (np as Dictionary)["pos"]
			for r in fd.solid_rects:
				if _circle_hits(p2, r as Rect2, RADIUS):
					clear_ok = false
					print("  IN_SOLID %s %s pos=(%d,%d) rect=%s" % [key,
						String((np as Dictionary)["id"]), int(p2.x), int(p2.y), str(r)])
					break
		_ok(clear_ok, "G1 %s no npc overlaps any solid_rect" % key)

		# --- facing 只有 left/right ---
		var face_ok := true
		for np in lst:
			var fc := String((np as Dictionary)["facing"])
			if fc != "left" and fc != "right":
				face_ok = false
		_ok(face_ok, "G1 %s facing in {left,right}" % key)

		# ---------------- G2 ----------------
		var ents: Array = wv._collect_front()
		var npc_ents: Array = []
		var max_wall := -INF
		var min_wall := INF
		for e in ents:
			var ed: Dictionary = e
			match String(ed["kind"]):
				"npc":
					npc_ents.append(ed)
				"walls":
					var wy := float(ed["sort_y"])
					max_wall = maxf(max_wall, wy)
					min_wall = minf(min_wall, wy)
		_ok(npc_ents.size() == need,
			"G2 %s npc entries in front layer == %d (got %d)" % [key, need, npc_ents.size()])

		# sort_y 口径：与玩家同一条脚线表达。玩家 pos 是身体中心（脚底 = pos.y + 14），
		# NPC pos 本身就是脚底 ⇒ 键 = pos.y + RADIUS * 0.7 - RADIUS（v1 少了这个 -RADIUS）。
		var key_ok := true
		for e in npc_ents:
			var np2: Dictionary = (e as Dictionary)["npc"]
			var p3: Vector2 = np2["pos"]
			if not is_equal_approx(float((e as Dictionary)["sort_y"]),
					p3.y + RADIUS * 0.7 - RADIUS):
				key_ok = false
		_ok(key_ok, "G2 %s npc sort_y == pos.y + RADIUS*0.7 - RADIUS (player foot line)" % key)

		var occl := 0
		for e in npc_ents:
			if float((e as Dictionary)["sort_y"]) < max_wall:
				occl += 1
		_ok(occl >= 1, "G2 %s at least one npc with sort_y < max walls sort_y (occludable=%d)" % [key, occl])
		if occl >= 1:
			g2_frames += 1

		# 排序结果仍按 sort_y 递增（插 NPC 没破坏 :451 的单一脚线口径）
		var mono := true
		for i in range(1, ents.size()):
			if float((ents[i] as Dictionary)["sort_y"]) < float((ents[i - 1] as Dictionary)["sort_y"]):
				mono = false
		_ok(mono, "G2 %s sort_y monotonic after inserting npc" % key)

		print("  G2DATA %s npcs=%d walls_min=%.1f walls_max=%.1f occludable=%d" % [
			key, npc_ents.size(), min_wall, max_wall, occl])

	_ok(g2_frames == EXPECT.size(), "G2 all %d frames have an occludable npc (got %d)" % [EXPECT.size(), g2_frames])

	# ---------------- G2b：玩家与 NPC 的先后（双向，证明真的在同一条排序链里）----------------
	# 取 a1_1926 的第一个 NPC：玩家站它北边 20px → 玩家先画、NPC 后画（NPC 盖玩家）；
	# 站它南边 20px → 玩家后画（玩家盖 NPC）。两个方向都成立才算「接进了 y-sort」。
	print("-- G2b player vs npc depth --")
	var a1fid := "a1_1926"
	if by_frame.has(a1fid) and frames_by_id.has(a1fid):
		var fd1 := FrameData.new()
		fd1.setup(frames_by_id[a1fid])
		wv.show_frame(fd1, false)
		var pl := Player.new()
		root.add_child(pl)
		wv.set_player_ref(pl)
		var np0: Dictionary = (by_frame[a1fid] as Array)[0]
		var np0_pos: Vector2 = np0["pos"]
		for case in [["north", -20.0, true], ["south", 20.0, false]]:
			var cname := String(case[0])
			var dy := float(case[1])
			var npc_after := bool(case[2])
			wv.set_player_state(np0_pos + Vector2(0.0, dy), Vector2.UP, false, 0.0, false, false)
			var e2: Array = wv._collect_front()
			var i_npc := -1
			var i_ply := -1
			for i in range(e2.size()):
				var k := String((e2[i] as Dictionary)["kind"])
				if k == "npc" and i_npc < 0:
					i_npc = i
				elif k == "player":
					i_ply = i
			if npc_after:
				_ok(i_npc > i_ply, "G2b player %s of npc -> npc drawn after player (npc=%d player=%d)" % [cname, i_npc, i_ply])
			else:
				_ok(i_ply > i_npc, "G2b player %s of npc -> player drawn after npc (npc=%d player=%d)" % [cname, i_npc, i_ply])

		# ---------------- G2c：跨类同脚线（v1 差 14px 的回归门）----------------
		# 玩家的 pos 是身体中心、脚底 = pos.y + 14；把玩家 pos 放到 npc_pos.y - 14，
		# 两者脚底就重合 ⇒ 排序键必须**相等**。v1 里 NPC 的键恒比玩家大 14px，这条必红。
		print("-- G2c same foot line: player key == npc key --")
		wv.set_player_state(np0_pos - Vector2(0.0, RADIUS), Vector2.UP, false, 0.0, false, false)
		var e3: Array = wv._collect_front()
		var k_npc := NAN
		var k_ply := NAN
		for i in range(e3.size()):
			var ed2: Dictionary = e3[i]
			var k2 := String(ed2["kind"])
			if k2 == "npc" and is_nan(k_npc):
				k_npc = float(ed2["sort_y"])
			elif k2 == "player":
				k_ply = float(ed2["sort_y"])
		_ok(not is_nan(k_npc) and not is_nan(k_ply) and is_equal_approx(k_npc, k_ply),
			"G2c same foot line -> npc key == player key (npc=%.2f player=%.2f)" % [k_npc, k_ply])

		wv.set_player_ref(null)
		pl.queue_free()

	wv.queue_free()
	print("NPC_CHECK_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)
