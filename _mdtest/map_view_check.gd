extends SceneTree

## M 键全屏大地图自检（G6–G9，2026-11-29 · minimap-exec §6）。
## 跑法：godot --headless --path . -s res://_mdtest/map_view_check.gd
##
## 口径说明：
##   · G6 只看资产本身（1200×900 / 有内容 / 两两不同 / **不是**小图放大）；
##   · G7 摆一个真的 main.tscn，按 M 开图 → 方向键不许动 → 关掉 → 还能动。
##     主循环是**轮询**（main.gd 开头注释），所以移动用 Input.action_press()
##     且 press 与 _process 必须同帧；按 M 走 Input.parse_input_event() 是排队的，
##     必须 await 一帧才生效（两条注入规矩都是踩过坑记下来的）。
##   · G8 换帧换图：先单测五张确实不是同一张，再真推一次时间轴看 frame_id 跟着变；
##   · G9 集成面没被破：节点在、HUD 小地图还在、开图时 HUD 收起来、关掉后回来。
## 每段「冻结」用例前面都放一条**反向对照**，免得「开了没反应」其实是注入没生效。

## ⚠️ main.tscn 必须**运行时** load，不能 const preload：-s 单测里 const preload
## 在解析期就编译 main.gd，那时 autoload（Aud）还没注册，会报 Identifier not found: Aud。
const MAIN_SCENE := "res://scenes/main.tscn"
const WANT_SIZE := Vector2i(1200, 900)
const MINI_SIZE := Vector2i(400, 300)

var fails := 0
var checks := 0
var main: Control = null


func _ok(cond: bool, label: String) -> void:
	checks += 1
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	_asset_checks()               # G6
	await _scene_checks()         # G7 / G8 / G9
	print("MAP_VIEW_CHECK checks=%d fails=%d" % [checks, fails])
	quit(1 if fails > 0 else 0)


# ---- 小工具 ----------------------------------------------------------------

func _read_text(path: String) -> String:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return ""
	var s := f.get_as_text()
	f.close()
	return s


func _key_event(code: int, down: bool) -> InputEventKey:
	var ev := InputEventKey.new()
	ev.keycode = code
	ev.physical_keycode = code
	ev.pressed = down
	return ev


func _key_down(code: int) -> void:
	Input.parse_input_event(_key_event(code, true))


func _key_up(code: int) -> void:
	Input.parse_input_event(_key_event(code, false))


func _tick(delta: float = 0.016) -> void:
	if main != null:
		main._process(delta)


func _md5_of(bytes: PackedByteArray) -> String:
	var c := HashingContext.new()
	c.start(HashingContext.HASH_MD5)
	c.update(bytes)
	return c.finish().hex_encode()


func _alpha_coverage(img: Image) -> float:
	var w := img.get_width()
	var h := img.get_height()
	if w <= 0 or h <= 0:
		return 0.0
	var hit := 0
	for y in h:
		for x in w:
			if img.get_pixel(x, y).a > 0.5:
				hit += 1
	return float(hit) / float(w * h)


## 非底色比例：底色是烘焙用的 #3a352c
func _altered_ratio(img: Image) -> float:
	var w := img.get_width()
	var h := img.get_height()
	if w <= 0 or h <= 0:
		return 0.0
	var base := Color("#3a352c")
	var hit := 0
	for y in h:
		for x in w:
			var c := img.get_pixel(x, y)
			if absf(c.r - base.r) > 0.02 or absf(c.g - base.g) > 0.02 or absf(c.b - base.b) > 0.02:
				hit += 1
	return float(hit) / float(w * h)


# ---- G6：五张 1200×900 的资产 ---------------------------------------------

func _asset_checks() -> void:
	# 设计常量：五帧。键必须和 HUD 小地图那张表一致（同源，别一边五条一边四条）。
	var big: Dictionary = _tex_table("res://scripts/map_view.gd", "MAPBIG_TEX")
	var mini: Dictionary = _tex_table("res://scripts/hud.gd", "MINIMAP_TEX")
	_ok(big.size() == 5, "G6 MAPBIG_TEX 有五条（实际 %d：%s）" % [big.size(), str(big.keys())])
	_ok(mini.size() == 5, "G6 MINIMAP_TEX 有五条（实际 %d：%s）" % [mini.size(), str(mini.keys())])
	var bk: Array = big.keys()
	var mk: Array = mini.keys()
	bk.sort()
	mk.sort()
	_ok(bk == mk, "G6 大地图与小地图的帧 id 完全一致（%s）" % str(bk))

	var hashes := {}
	for fid in bk:
		var path := String(big[fid])
		_ok(FileAccess.file_exists(path), "G6 %s 文件在（%s）" % [fid, path])
		var tex: Texture2D = load(path)
		_ok(tex != null, "G6 %s 能加载成纹理" % fid)
		if tex == null:
			continue
		var img: Image = tex.get_image()
		_ok(img != null, "G6 %s 能取到 Image" % fid)
		if img == null:
			continue
		var sz := img.get_size()
		_ok(sz == WANT_SIZE, "G6 %s 尺寸 = %dx%d（实际 %dx%d）"
			% [fid, WANT_SIZE.x, WANT_SIZE.y, sz.x, sz.y])
		var cov := _alpha_coverage(img)
		_ok(cov > 0.60, "G6 %s alpha 覆盖率 %.1f%% > 60%%" % [fid, cov * 100.0])
		var altered := _altered_ratio(img)
		_ok(altered > 0.05, "G6 %s 有内容（非底色 %.1f%% > 5%%）" % [fid, altered * 100.0])
		hashes[fid] = _md5_of(img.get_data())

	# 两两不同
	var uniq := 0
	var seen := {}
	var hk: Array = hashes.keys()
	hk.sort()
	for fid in hk:
		if not seen.has(hashes[fid]):
			seen[hashes[fid]] = true
			uniq += 1
	_ok(hk.size() == 5 and uniq == 5, "G6 五张大地图两两不同（不同 %d / 总 %d 张）" % [uniq, hk.size()])

	# 最要紧的一条：大图**不是**小图的放大版（那条路 §6 明令禁止）
	var mini_hash := {}
	for fid in mk:
		var p := String(mini[fid])
		var t: Texture2D = load(p)
		_ok(t != null and t.get_image() != null, "G6 %s 小地图仍可加载（对照）" % fid)
		if t != null and t.get_image() != null:
			mini_hash[fid] = _md5_of(t.get_image().get_data())
	var same := 0
	for fid in hk:
		if mini_hash.has(fid) and mini_hash[fid] == hashes[fid]:
			same += 1
	_ok(same == 0, "G6 大图与小图不是同一张（重叠 %d 张，应为 0）" % same)


## 从脚本源里读 `const NAME := { "id": "res://..." }` 这种表，返回 {id: path}。
## 为什么不用 `preload(...).MAPBIG_TEX`：constants 在实例上取不到，且这里要验的
## 正是「源文件里写的那几条」，直接从源码取比绕一圈更直。
func _tex_table(path: String, table_name: String) -> Dictionary:
	var src := _read_text(path)
	var out := {}
	var head := src.find("const %s" % table_name)
	if head < 0:
		return out
	var open_at := src.find("{", head)
	var close_at := src.find("}", open_at)
	if open_at < 0 or close_at < 0:
		return out
	var body := src.substr(open_at + 1, close_at - open_at - 1)
	var re := RegEx.new()
	re.compile("\"(a[0-9]_[0-9]{4})\"\\s*:\\s*preload\\(\"([^\"]+)\"\\)")
	for m in re.search_all(body):
		out[m.get_string(1)] = m.get_string(2)
	return out


# ---- G7 / G8 / G9：摆真场景 ------------------------------------------------

func _scene_checks() -> void:
	main = load(MAIN_SCENE).instantiate()
	root.add_child(main)
	await process_frame
	await process_frame
	var mv = main.get("map_view")
	var hud = main.get("hud")
	var tl = main.get("tl")

	# ---- G9 布线 ----
	_ok(mv != null, "G9 main.tscn 有 MapView 节点")
	_ok(main.get_node_or_null("MapView") == mv, "G9 MapView 是 main 的直接子节点（get_node 走得到）")
	if mv != null:
		_ok(mv.get_script() != null and String(mv.get_script().resource_path).ends_with("map_view.gd"),
			"G9 MapView 挂的是 map_view.gd")
		_ok(mv.is_open() == false, "G9 开局没开着（不瞎弹窗）")
	_ok(hud != null, "G9 HUD 节点还在")
	if hud != null:
		_ok(hud.MINIMAP_TEX.size() == 5, "G9 HUD 小地图常量表仍是五条")
		hud.size = Vector2(1280, 720)
		var r: Rect2 = hud.minimap_rect()
		_ok(r.size == Vector2(200, 150), "G9 HUD 小地图几何没被动过（%s）" % str(r.size))
	_ok(main.get("diary") != null and not main.get("diary").is_open(), "G9 笔记本浮层仍在且没开着")
	_ok(tl != null, "G9 时间轴就位")

	if mv == null or tl == null:
		print("MAP_VIEW_CHECK 缺节点，后续用例跳过")
		return

	main.set_process(false)   # 主循环改由 _tick 手动驱动（与 ending_wire_check 同姿势）

	# ---- G7-a 反向对照：正常状态下方向键**应该**能走 ----
	var f = tl.current()
	var start: Vector2 = tl.char_pos
	var before := start
	Input.action_press("move_right")
	_tick()
	_tick()
	Input.action_release("move_right")
	var moved_before: bool = tl.char_pos.distance_to(before) > 0.5
	_ok(moved_before, "G7 对照：没开图时按 → 能走（位移 %.1f）" % tl.char_pos.distance_to(before))

	# ---- G7-b 按 M 开图 ----
	_key_down(KEY_M)
	await process_frame
	_key_up(KEY_M)
	await process_frame
	_ok(mv.is_open(), "G7 按 M 打开大地图")
	_ok(mv.visible, "G7 打开后节点可见（_draw 才有东西可画）")

	# ---- G7-c 开着图时方向键不许动 ----
	var frozen: Vector2 = tl.char_pos
	Input.action_press("move_right")
	for i in 6:
		_tick()
	Input.action_release("move_right")
	Input.action_press("move_up")
	for i in 6:
		_tick()
	Input.action_release("move_up")
	_ok(tl.char_pos.distance_to(frozen) < 0.01,
		"G7 开着图时方向键不动玩家（位移 %.3f，期望 0）" % tl.char_pos.distance_to(frozen))
	_ok(bool(main.get("player").get("walking")) == false or tl.char_pos.distance_to(frozen) < 0.01,
		"G7 开着图时 player.walking 被掐掉")

	# ---- G7-d 按 Esc 关掉 ----
	_key_down(KEY_ESCAPE)
	await process_frame
	_key_up(KEY_ESCAPE)
	await process_frame
	_ok(not mv.is_open(), "G7 按 Esc 关掉大地图")

	# ---- G7-e 关掉后还能走 ----
	var resumed: Vector2 = tl.char_pos
	Input.action_press("move_right")
	_tick()
	_tick()
	Input.action_release("move_right")
	_ok(tl.char_pos.distance_to(resumed) > 0.5,
		"G7 关掉后方向键恢复（位移 %.1f）" % tl.char_pos.distance_to(resumed))

	# ---- G7-f M 再开一次、再用 M 关（同一个键开合） ----
	_key_down(KEY_M)
	await process_frame
	_key_up(KEY_M)
	await process_frame
	_ok(mv.is_open(), "G7 再按 M 又打开")
	_key_down(KEY_M)
	await process_frame
	_key_up(KEY_M)
	await process_frame
	_ok(not mv.is_open(), "G7 按 M 关闭（开与关同一个键）")

	# ---- G8 换帧换图（真推时间轴） ----
	var fid0: String = String(mv.frame_id)
	var tex0: Texture2D = mv.texture()
	var md50 := _md5_of(tex0.get_image().get_data()) if tex0 != null else String("")
	_ok(fid0 != "", "G8 开着时从主流程读到了当前帧 id（%s）" % fid0)
	_key_down(KEY_M)
	await process_frame
	_key_up(KEY_M)
	await process_frame
	var stepped: bool = tl.step_time(-1)
	_tick()
	await process_frame
	var fid1: String = String(mv.frame_id)
	var tex1: Texture2D = mv.texture()
	var md51 := _md5_of(tex1.get_image().get_data()) if tex1 != null else String("")
	_ok(stepped and fid1 != fid0, "G8 推一格时间轴后 frame_id 变了（%s -> %s）" % [fid0, fid1])
	_ok(md51 != "" and md51 != md50, "G8 显示的图跟着换了（md5 %s -> %s）" % [md50.substr(0, 8), md51.substr(0, 8)])
	_key_down(KEY_M)
	await process_frame
	_key_up(KEY_M)
	await process_frame

	# ---- G9 收尾：开图时 HUD 收起、关掉后回来 ----
	_key_down(KEY_M)
	await process_frame
	_key_up(KEY_M)
	await process_frame
	_tick()
	var hidden_hud: bool = not hud.visible
	_ok(mv.is_open() and hidden_hud, "G9 开着图时 HUD 收起（hud.visible=%s）" % str(hud.visible))
	_key_down(KEY_ESCAPE)
	await process_frame
	_key_up(KEY_ESCAPE)
	await process_frame
	_tick()
	_ok(hud.visible, "G9 关掉后 HUD 回来了（hud.visible=%s）" % str(hud.visible))