extends SceneTree

## N3 · NPC 分年代贴图自检（E1~E4）
## 运行：
##   godot --headless --path . -s res://_mdtest/npc_era_check.gd
##
## E1 12 张 assets/npc/<id>_<frame>.png 存在 / 32x64 / RGBA / 不透明像素 >= 700
## E2 切 5 帧走真实 _draw() 回调，断言 _draw_npc 命中的 resource_path 带该帧 id，
##    12 条无一条回退到旧 assets/npc/<id>.png
## E3 同一运行里 w1@a1_1926 与 w1@a3_1976 的 Texture2D get_instance_id() 必须不同
##    （缓存 key 不带帧名时这里必红 —— 两张年代图会被同一张顶掉）
## E4 1926/1951/1976/2001 四档贴图：不透明像素平均饱和度 <= 0.30、平均明度 <= 0.50
##    （2026 不限：§3 允许深灰开衫/墨绿，饱和压不下来也不必压）
## E8 领口区 y26..31 内原画三种 GOLD（前襟金扣）像素数必须 = 0
##    （只改色不改形时，高立领+金扣的"西幻"读法还在，这条盯的是形状被重画掉）
## E9 鞋区 y58..63 内 max(r,g,b) < 40 的像素占比 <= 60%
##    （高筒皮靴是一坨黑；布鞋要有鞋面+鞋底两个层次）
##
## 说明：_draw_npc 的取路径逻辑只在 _draw() 里跑，所以用 Probe 子类包一层真实的
## _draw() 回调后读 _npc_tex_cache 的实际 resource_path。若 headless 下引擎不派发
## NOTIFICATION_DRAW（某些构建会），退回「直接调 _draw_npc」并打 NOTE，断言口径不变。

const NpcData = preload("res://scripts/npc.gd")
const FrameData = preload("res://scripts/frame_data.gd")
const WorldView = preload("res://scripts/world_view.gd")

const DIR := "res://assets/npc/"
const OPAQUE_MIN := 700
const SAT_MAX := 0.30
const VAL_MAX := 0.50
## 2026 只做存在性/尺寸检查，不做色度门禁
const SAT_FRAMES := ["a1_1926", "a2_1951", "a3_1976", "a4_2001"]
## 原画（美术资产/主角/Sprite-主角-Sheet.png 帧 9）领口那三阶金的精确 RGB。
## 用**精确等值**比对而不是给容差：贴图管线里 GOLD 是被 remap 换色的，
## 只要还有一处沿用原画的金色，就说明那块的形状没被重画（这正是 E8 要抓的）。
const GOLD_RGB := [Color8(176, 134, 24), Color8(205, 160, 76), Color8(236, 220, 128)]
const E8_Y0 := 26
const E8_Y1 := 31
const E9_Y0 := 58
const E9_Y1 := 63
const E9_BLACK_MAX := 40
const E9_BLACK_RATIO_MAX := 0.60
const ERA_FILES := [
	"w1_a1_1926", "w2_a1_1926",
	"w1_a2_1951", "w2_a2_1951", "m1_a2_1951", "m2_a2_1951",
	"w1_a3_1976", "w2_a3_1976",
	"m1_a4_2001", "m2_a4_2001",
	"w3_a5_2026", "m3_a5_2026",
]

var fails := 0


class Probe extends WorldView:
	## 记下每次真实 _draw() 之后缓存里的 (key -> resource_path)，用于证明命中了哪条路径。
	var seen: Dictionary = {}

	func _draw() -> void:
		super._draw()
		for k in _npc_tex_cache.keys():
			var t = _npc_tex_cache[k]
			seen[String(k)] = String(t.resource_path) if t != null else ""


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


## 不透明像素数 + 平均饱和度/明度（只在 alpha>0.5 的像素上统计，与本项目其它色度探针同口径）
func _stats(tex: Texture2D) -> Dictionary:
	var img: Image = tex.get_image()
	if img == null:
		return {"opaque": -1, "sat": -1.0, "val": -1.0, "fmt": -1, "w": 0, "h": 0}
	if img.is_compressed():
		img.decompress()
	var opaque := 0
	var sum_s := 0.0
	var sum_v := 0.0
	var w := img.get_width()
	var h := img.get_height()
	for y in range(h):
		for x in range(w):
			var c: Color = img.get_pixel(x, y)
			if c.a <= 0.5:
				continue
			opaque += 1
			var mx: float = maxf(c.r, maxf(c.g, c.b))
			var mn: float = minf(c.r, minf(c.g, c.b))
			sum_s += 0.0 if mx <= 0.0 else (mx - mn) / mx
			sum_v += mx
	var n: int = maxi(opaque, 1)
	return {
		"opaque": opaque, "sat": sum_s / n, "val": sum_v / n,
		"fmt": img.get_format(), "w": w, "h": h,
	}


## E8/E9 用：一块图里领口区的金色像素数 + 鞋区的"纯黑"占比。
## 口径与 lab/_npc_cloth_stat.py 一致（那边是画图时的同一套判定），两边对不上就是两边之一写错了。
func _zone_stats(img: Image) -> Dictionary:
	var gold := 0
	var shoe_opaque := 0
	var shoe_black := 0
	var w := img.get_width()
	var h := img.get_height()
	for y in range(h):
		for x in range(w):
			var c: Color = img.get_pixel(x, y)
			if c.a <= 0.5:
				continue
			var r := int(round(c.r * 255.0))
			var g := int(round(c.g * 255.0))
			var b := int(round(c.b * 255.0))
			if y >= E8_Y0 and y <= E8_Y1:
				for gc in GOLD_RGB:
					if r == int(gc.r8) and g == int(gc.g8) and b == int(gc.b8):
						gold += 1
						break
			if y >= E9_Y0 and y <= E9_Y1:
				shoe_opaque += 1
				if maxi(r, maxi(g, b)) < E9_BLACK_MAX:
					shoe_black += 1
	var ratio := 0.0 if shoe_opaque == 0 else float(shoe_black) / float(shoe_opaque)
	return {"gold": gold, "shoe_opaque": shoe_opaque, "shoe_black": shoe_black, "ratio": ratio}


func _run() -> void:
	# ---------------- E1 ----------------
	print("-- E1 textures --")
	var texs := {}
	for name in ERA_FILES:
		var pname := String(name)
		var path := DIR + pname + ".png"
		var exists := ResourceLoader.exists(path)
		_ok(exists, "E1 exists " + path)
		if not exists:
			continue
		var tex: Texture2D = load(path)
		_ok(tex != null, "E1 loads as Texture2D " + pname)
		if tex == null:
			continue
		_ok(tex.get_width() == 32 and tex.get_height() == 64,
			"E1 %s size 32x64 (got %dx%d)" % [pname, tex.get_width(), tex.get_height()])
		var st := _stats(tex)
		_ok(int(st["fmt"]) == Image.FORMAT_RGBA8, "E1 %s RGBA8 (fmt=%d)" % [pname, int(st["fmt"])])
		_ok(int(st["opaque"]) >= OPAQUE_MIN,
			"E1 %s opaque >= %d (got %d)" % [pname, OPAQUE_MIN, int(st["opaque"])])
		print("  E1DATA %s opaque=%d sat=%.3f val=%.3f" % [
			pname, int(st["opaque"]), float(st["sat"]), float(st["val"])])
		texs[pname] = {"tex": tex, "st": st}

	# ---------------- E4 ----------------
	print("-- E4 palette discipline (1926/1951/1976/2001) --")
	for name in ERA_FILES:
		if not texs.has(name):
			continue
		var fid := ""
		for f in SAT_FRAMES:
			if String(name).ends_with(String(f)):
				fid = String(f)
		if fid == "":
			print("  E4SKIP %s (a5_2026 unconstrained)" % name)
			continue
		var st2: Dictionary = texs[name]["st"]
		_ok(float(st2["sat"]) <= SAT_MAX,
			"E4 %s mean saturation <= %.2f (got %.3f)" % [name, SAT_MAX, float(st2["sat"])])
		_ok(float(st2["val"]) <= VAL_MAX,
			"E4 %s mean value <= %.2f (got %.3f)" % [name, VAL_MAX, float(st2["val"])])

	# ---------------- E8 / E9（服饰中国化：领口金饰消失 / 鞋不再是黑靴）----------------
	print("-- E8/E9 costume zones --")
	for name in ERA_FILES:
		if not texs.has(name):
			continue
		var pz := String(name)
		var zi: Texture2D = texs[pz]["tex"]
		var zimg: Image = zi.get_image()
		if zimg == null:
			_ok(false, "E8 %s image readable" % pz)
			continue
		if zimg.is_compressed():
			zimg.decompress()
		var zs := _zone_stats(zimg)
		_ok(int(zs["gold"]) == 0,
			"E8 %s collar y%d..%d GOLD=0 (got %d)" % [pz, E8_Y0, E8_Y1, int(zs["gold"])])
		_ok(float(zs["ratio"]) <= E9_BLACK_RATIO_MAX,
			"E9 %s shoe y%d..%d black_ratio <= %.2f (got %.3f)" % [
				pz, E9_Y0, E9_Y1, E9_BLACK_RATIO_MAX, float(zs["ratio"])])
		print("  ZONE %s gold=%d shoe_black=%d/%d=%.3f" % [
			pz, int(zs["gold"]), int(zs["shoe_black"]), int(zs["shoe_opaque"]), float(zs["ratio"])])
		# 抽两个点留证据：脚底最亮处 + 鞋口最暗处（E9 判的就是这种点）。
		# 顺带证明「Godot 读到的就是磁盘上那张图」，别让 import 缓存对不上还没人说。
		var px_line := ""
		for probe in [Vector2i(5, 58), Vector2i(20, 58), Vector2i(20, 62)]:
			var pc: Color = zimg.get_pixel(probe.x, probe.y)
			px_line += " (%d,%d)=%02x%02x%02x/a%d" % [
				probe.x, probe.y, int(round(pc.r * 255.0)), int(round(pc.g * 255.0)),
				int(round(pc.b * 255.0)), int(round(pc.a * 255.0))]
		print("  ZONEPX %s%s" % [pz, px_line])

	# ---------------- E2 / E3 ----------------
	print("-- E2/E3 real _draw path --")
	var doc: Variant = _read_json("res://data/frames.json")
	if typeof(doc) != TYPE_DICTIONARY:
		_ok(false, "E2 frames.json readable")
		print("NPC_ERA_DONE fails=%d" % fails)
		quit(1)
		return
	var frames_by_id := {}
	for f in (doc as Dictionary)["frames"]:
		frames_by_id[String((f as Dictionary)["id"])] = f

	var all: Array = NpcData.load_all()
	var pairs: Array = []
	for np in all:
		pairs.append([String((np as Dictionary)["id"]), String((np as Dictionary)["frame"])])

	var wv := Probe.new()
	root.add_child(wv)

	var frame_ids: Array = ["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]
	var draw_live := false
	var drew := 0
	for i in range(frame_ids.size()):
		var fid := String(frame_ids[i])
		if not frames_by_id.has(fid):
			_ok(false, "E2 frame %s in frames.json" % fid)
			continue
		var fd := FrameData.new()
		fd.setup(frames_by_id[fid])
		wv.show_frame(fd, false)
		wv.queue_redraw()
		await process_frame
		await process_frame
		await process_frame
		if i == 0:
			draw_live = not wv._npc_tex_cache.is_empty()
			if not draw_live:
				print("  NOTE engine did not dispatch NOTIFICATION_DRAW in headless; "
					+ "calling _draw_npc directly (same path-selection code)")
		if draw_live:
			drew += 1
		else:
			# 兜底：直接调 _draw_npc（draw_* 调用在非 _draw 环境会报错，但缓存赋值在前，
			# 取路径逻辑已真实执行过 —— 断言口径与 _draw 路线一致）
			for e in wv._collect_front():
				if String((e as Dictionary)["kind"]) == "npc":
					wv._draw_npc((e as Dictionary)["npc"], Vector2.ZERO, Color.WHITE, 1.0, false)
	print("  E2MODE draw_callback=%s frames_drawn=%d" % [str(draw_live), drew])

	var hit_ok := 0
	for pr in pairs:
		var nid := String((pr as Array)[0])
		var fid := String((pr as Array)[1])
		var key := nid + "@" + fid
		var want := DIR + nid + "_" + fid + ".png"
		var legacy := DIR + nid + ".png"
		var got := ""
		var cached = wv._npc_tex_cache.get(key)
		if cached != null:
			got = String((cached as Texture2D).resource_path)
		_ok(got == want, "E2 %s hits %s (got '%s')" % [key, want, got])
		_ok(got != legacy, "E2 %s did NOT fall back to legacy %s" % [key, legacy])
		if got == want:
			hit_ok += 1
	_ok(hit_ok == pairs.size(), "E2 all %d npc draws hit era texture (got %d)" % [pairs.size(), hit_ok])

	# E3：同一运行里两张 w1 年代图必须是不共享的 Texture2D 实例
	var k1 := "w1@a1_1926"
	var k3 := "w1@a3_1976"
	var t1: Texture2D = wv._npc_tex_cache.get(k1)
	var t3: Texture2D = wv._npc_tex_cache.get(k3)
	_ok(t1 != null and t3 != null, "E3 both w1 era textures cached")
	if t1 != null and t3 != null:
		var i1 := t1.get_instance_id()
		var i3 := t3.get_instance_id()
		_ok(i1 != i3, "E3 w1@a1_1926 id=%d != w1@a3_1976 id=%d" % [i1, i3])
		print("  E3DATA w1@a1_1926=%s id=%d | w1@a3_1976=%s id=%d" % [
			t1.resource_path, i1, t3.resource_path, i3])
		var img1: Image = t1.get_image()
		var img3: Image = t3.get_image()
		_ok(img1 != null and img3 != null and img1.get_data() != img3.get_data(),
			"E3 pixel data of the two w1 era textures differ")

	wv.queue_free()
	# ---------------- E7（只有开窗口时才跑：--headless 下没有 viewport 纹理）----------------
	if DisplayServer.get_name() != "headless":
		await _shots()
	else:
		print("  E7SKIP headless (no viewport texture); run without --headless for shots")
	print("NPC_ERA_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


## ---------------- E7 实机截图 ----------------
## 与 lab/_npc_shot3.gd 同姿势：load main.tscn -> tl.char_pos -> 等镜头跟上 -> 存根 viewport。
## tl.index 初始落在 start_frame（A5=4），往回退必须 step_time(-1)。
const SHOT_DIR := "res://lab/_shots"


func _wait(sec: float) -> void:
	var t0 := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t0 < int(sec * 1000000.0):
		await process_frame


func _shot(fname: String) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(SHOT_DIR + "/" + fname)
	print("  SHOT " + fname)


## 站位：想站的点被墙占了就按 32/64/96 的环找最近的空位（半径 14 的圆柱判定由 tl 负责）
func _walkable_near(tl, want: Vector2) -> Vector2:
	if tl.is_walkable(want):
		return want
	var ring := [32.0, 64.0, 96.0]
	var dirs := [Vector2(0, -1), Vector2(1, 0), Vector2(0, 1), Vector2(-1, 0),
		Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1)]
	for r in ring:
		for d in dirs:
			var p: Vector2 = want + (d as Vector2) * float(r)
			if tl.is_walkable(p):
				return p
	return want


func _shots() -> void:
	print("-- E7 real-machine shots (windowed) --")
	if not ResourceLoader.exists("res://scenes/main.tscn"):
		_ok(false, "E7 scenes/main.tscn exists")
		return
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _wait(0.8)
	var tl = main.get("tl")
	if tl == null:
		_ok(false, "E7 main.tl reachable")
		return
	# anchor = 该帧两名 NPC 的中点附近（NPC 就摆在地标旁），站位离它 <= 96 = 3 格
	# 2026-11-28 v6 整体右移 10 格（ΔX=+320）：下表 anchor / spot 的 x 已同步 +320，y 不变。
	var plan: Array = [
		{"idx": 0, "file": "era_a1.png", "tag": "a1_1926", "anchor": Vector2(784, 288)},
		{"idx": 2, "file": "era_a3.png", "tag": "a3_1976", "anchor": Vector2(4336, 512)},
		{"idx": 3, "file": "era_a4.png", "tag": "a4_2001", "anchor": Vector2(3120, 1184)},
		# a5：老槐是 frames.json 的 shape#9 —— center(2368,1664) r=96（v5 世界重构后从 r=160 收小），
		# 两个 NPC m3(2240,1664)/w3(2496,1664) 站在圆心左右各 128px，已经在圆外；
		# 锚点仍取地标本身，容差放宽到 200 是为镜头 FOLLOW 与贴图遮挡留余量。
		{"idx": 4, "file": "era_a5.png", "tag": "a5_2026", "anchor": Vector2(2368, 1664),
			"spot": Vector2(2368, 1840), "tol": 200.0,
			"note": "老槐树冠占位圆(shape#9 r=96)居中，NPC 在圆外；玩家站南侧 1840 便于同框"},
	]
	for it in plan:
		var want := int((it as Dictionary)["idx"])
		var tag := String((it as Dictionary)["tag"])
		# tl.index 初始在 start_frame，一律先对齐到目标帧（后退 -1 / 前进 +1 两条路都走）
		while int(tl.index) > want:
			tl.step_time(-1)
		while int(tl.index) < want:
			tl.step_time(1)
		_ok(int(tl.index) == want, "E7 switched to frame index %d (%s)" % [want, tag])
		var anchor: Vector2 = (it as Dictionary)["anchor"]
		var want_spot: Vector2 = (it as Dictionary).get("spot", anchor)
		var tol := float((it as Dictionary).get("tol", 96.0))
		var spot := _walkable_near(tl, want_spot)
		tl.char_pos = spot
		await _wait(1.0)   # 镜头 FOLLOW 9.0 跟上
		var cur_id := String(tl.current().id)
		_ok(cur_id == tag, "E7 frame id == %s (got %s)" % [tag, cur_id])
		_ok(spot.distance_to(anchor) <= tol,
			"E7 player within %.0f px of %s anchor (d=%.1f)" % [tol, tag, spot.distance_to(anchor)])
		if (it as Dictionary).has("note"):
			print("  E7NOTE %s: %s" % [tag, String((it as Dictionary)["note"])])
		print("  E7POS %s player=(%d,%d) anchor=(%d,%d)" % [
			tag, int(spot.x), int(spot.y), int(anchor.x), int(anchor.y)])
		await _shot(String((it as Dictionary)["file"]))
	main.queue_free()
	await _wait(0.2)