extends SceneTree

## R1c 虚化位移自检 —— docs/PROMPT-phase-move-exec.md §4 的 P1–P5。
##
## 为什么这里**不 preload main.gd**：main.gd 直接写 `Aud.play(...)`，而 `-s` 单测在
## autoload 注册之前就编译脚本 ⇒ `Compile Error: Identifier not found: Aud`。
## 所以分两层验：
##   · 位移数学（速度 / 四向 / 无弹射 / 出墙即实体 / 回不去）→ timeline.gd 的纯函数，
##     而 main.gd 调的就是这几个函数（不存在「测试算一套、界面算另一套」）；
##   · 主循环的接线（四向动作名、four_way 分派、虚化里不响脚步）→ main.gd 源码断言。
##
## 跑法见任务书 §6；最后一行固定输出 `PHASE_MOVE_CHECK_DONE fails=<n>`。

const Timeline = preload("res://scripts/timeline.gd")
const FrameData = preload("res://scripts/frame_data.gd")

## 与 main.gd 同值的速度。刻意在这里再写一份：main.gd 若改了 PLAYER_SPEED，
## 下面的 S0 源码断言会红 —— 否则测试会跟着一起变，永远绿。
const PLAYER_SPEED := 180.0
const DELTA := 1.0 / 60.0
const STEP_PX := PLAYER_SPEED * DELTA      # 3.0px / 帧
const DIRS := [Vector2.RIGHT, Vector2.LEFT, Vector2.DOWN, Vector2.UP]
const DIR_NAMES := ["右", "左", "下", "上"]

var fails := 0
var warns := 0


func _init() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FAIL load_frames")
		quit(1)
		return

	var fr = tl.current()
	print("WORLD=%.0fx%.0f FRAMES=%d START=%d(%s) RECTS=%d" % [
		tl.world_size.x, tl.world_size.y, tl.frames.size(),
		tl.index, fr.id, fr.solid_rects.size()])

	_speed_source()
	_p1(tl)
	_p2(tl)
	_p3_p4_p5(tl)
	_main_wiring()

	print("PHASE_MOVE_CHECK_DONE fails=%d" % fails)
	quit(0 if fails == 0 else 1)


func _ok(cond: bool, msg: String) -> void:
	if cond:
		print("  OK   %s" % msg)
	else:
		fails += 1
		print("  FAIL %s" % msg)


# --- S0：速度常量对照 -------------------------------------------------------
## P1 的前置：main.gd 的 PLAYER_SPEED 必须仍是本文件这份常量（不许偷偷加速度）。
func _speed_source() -> void:
	print("S0 main.gd 的速度常量与本测试同值")
	var src := FileAccess.get_file_as_string("res://scripts/main.gd")
	_ok(src.find("const PLAYER_SPEED := %.1f" % PLAYER_SPEED) >= 0,
		"main.gd 有 const PLAYER_SPEED := %.1f（虚化不另设速度）" % PLAYER_SPEED)


# --- P1：速度保真 -----------------------------------------------------------
func _p1(tl) -> void:
	var want := PLAYER_SPEED * 1.0
	print("P1 虚化中按住一个方向 60 帧（delta=1/60）⇒ 位移 = %.1fpx（误差 ≤2%%）" % want)
	var case: Variant = _run_case(tl, Vector2.RIGHT, want + 20.0)
	if case == null:
		_ok(false, "找不到「足够长、全程压在实体里」的矩形，无法做直线速度测试")
		return

	tl.index = int(case["index"])
	tl.exit_phasing()
	tl.char_pos = case["p"]
	tl.enter_phasing()
	var start: Vector2 = tl.char_pos
	var d: Vector2 = case["dir"]
	for i in 60:
		tl.move_phased(d * PLAYER_SPEED * DELTA)
	var moved: float = tl.char_pos.distance_to(start)
	var err := absf(moved - want) / want * 100.0
	print("  起点 %s（帧 %d，矩形 %s）→ 走 %.2fpx" % [
		str(start), tl.index, str(case["rect"]), moved])
	_ok(err <= 2.0, "60 帧位移 %.3fpx，误差 %.2f%%（≤2%%）" % [moved, err])
	_ok(tl.phasing, "60 帧全程仍在实体里（没有提前出墙污染速度读数）")


# --- P2：四向都能动 ---------------------------------------------------------
func _p2(tl) -> void:
	print("P2 四向都能动（上/下/左/右各 10 帧，位移方向与输入一致）")
	var want := PLAYER_SPEED * DELTA * 10.0
	for k in DIRS.size():
		var d: Vector2 = DIRS[k]
		var case: Variant = _run_case(tl, d, 40.0)
		if case == null:
			_ok(false, "%s：找不到可用的实体矩形" % DIR_NAMES[k])
			continue
		tl.index = int(case["index"])
		tl.exit_phasing()
		tl.char_pos = case["p"]
		tl.enter_phasing()
		var start: Vector2 = tl.char_pos
		for i in 10:
			tl.move_phased(d * PLAYER_SPEED * DELTA)
		var dv: Vector2 = tl.char_pos - start
		var err := dv.distance_to(d * want)
		_ok(err <= 0.05 and dv.dot(d) > 0.0,
			"%s：位移 %s（长度 %.3f，期望径向 %.1f，偏差 %.4f）" % [
				DIR_NAMES[k], str(dv), dv.length(), want, err])
		_ok(tl.phasing, "%s：这 10 帧仍在实体里（读数没被出墙打断）" % DIR_NAMES[k])


# --- P3 / P4 / P5 -----------------------------------------------------------
func _p3_p4_p5(tl) -> void:
	print("P3 无弹射：逐帧位移 ≤ PLAYER_SPEED*delta*1.05（进入 / 离开实体那一帧也不许跳）")
	print("P4 出墙即实体：位置落到自由格的那一帧 tl.phasing 已为 false")
	print("P5 回不去：实体化后朝墙里推 60 帧，位置不得进 solid")

	var pick: Variant = _exit_case(tl)
	if pick == null:
		_ok(false, "找不到「实体紧挨自由面」的样例，P3–P5 无法测")
		return

	tl.index = int(pick["index"])
	var fr = tl.current()
	var d: Vector2 = pick["dir"]
	var start: Vector2 = pick["p"]

	# 进入虚化本身必须零位移（旧 push_out 是把人弹到最近自由格，那就是「弹射」）。
	tl.exit_phasing()
	tl.char_pos = start
	var before_enter: Vector2 = tl.char_pos
	tl.enter_phasing()
	_ok(tl.char_pos.distance_to(before_enter) < 0.001,
		"enter_phasing 不改坐标（进入那一帧零位移，不是弹射）")

	var prev: Vector2 = tl.char_pos
	var max_step := 0.0
	var exit_frame := -1
	for i in 240:
		tl.move_phased(d * PLAYER_SPEED * DELTA)
		max_step = maxf(max_step, prev.distance_to(tl.char_pos))
		prev = tl.char_pos
		if not tl.phasing:
			exit_frame = i
			break

	_ok(max_step <= STEP_PX * 1.05,
		"逐帧最大位移 %.3fpx（上限 %.3f * 1.05 = %.3f）" % [max_step, STEP_PX, STEP_PX * 1.05])
	_ok(exit_frame >= 0, "240 帧内走出了实体（第 %d 帧，起点 %s → 落点 %s）" % [
		exit_frame, str(start), str(tl.char_pos)])
	_ok(exit_frame >= 0 and not tl.phasing and fr.is_free(tl.char_pos),
		"离开实体那一帧 phasing 已为 false 且落点是自由格")
	_ok(exit_frame >= 0 and fr.is_free(tl.char_pos) and tl.is_walkable(tl.char_pos),
		"同一帧 is_walkable 已恢复查实体（无「刚结束免碰撞」窗口）")
	if exit_frame < 0:
		return

	# P5：原地掉头朝墙里走，60 帧内一次都不许进 solid。
	var back := -d
	var p5_start: Vector2 = tl.char_pos
	var violated := 0
	for i in 60:
		tl.move_space(back * PLAYER_SPEED * DELTA)
		if not fr.is_free(tl.char_pos):
			violated += 1
	var p5_moved: float = tl.char_pos.distance_to(p5_start)
	_ok(violated == 0, "60 帧里 0 帧进 solid（实测违规 %d 帧）" % violated)
	_ok(p5_moved < STEP_PX * 3.0,
		"确实被墙挡住：60 帧只挪 %.2fpx（< %.1fpx = 3 帧的量）" % [p5_moved, STEP_PX * 3.0])
	_ok(not tl.phasing, "全程没有偷偷回到虚化（phasing = false）")


# --- 样例搜索 ---------------------------------------------------------------

## 找一块实体矩形 + 起点：从起点沿 dir 连续走 need 像素，全程 is_free()=false。
## 起点 = 矩形沿 dir 反向那一端往里 inset 8px、横向居中（等价于旧「贴着墙内侧」）。
## 返回 {"index", "p", "dir", "rect"}，找不到返回 null。
func _run_case(tl, dir: Vector2, need: float) -> Variant:
	for k in tl.frames.size():
		var fr = tl.frames[k]
		var horiz := absf(dir.x) > 0.5
		for cand in fr.solid_rects:
			var r: Rect2 = cand
			var along: float = r.size.x if horiz else r.size.y
			if along < need + 16.0:
				continue
			var p := _entry_point(r, dir, 8.0)
			if not tl.in_world(p) or not tl.in_world(p + dir * need):
				continue
			var all_solid := true
			var i := 0.0
			while i <= need + 0.001:
				if fr.is_free(p + dir * i):
					all_solid = false
					break
				i += 4.0
			if all_solid:
				return {"index": k, "p": p, "dir": dir, "rect": r}
	return null


## 找「实体紧挨自由面」的样例：距出口边 8px、横向居中的起点，沿 dir 走 40px 必到自由面。
## 返回 {"index", "p", "dir", "rect"}，找不到返回 null。
func _exit_case(tl) -> Variant:
	for k in tl.frames.size():
		var fr = tl.frames[k]
		for d in DIRS:
			var horiz := absf(d.x) > 0.5
			for cand in fr.solid_rects:
				var r: Rect2 = cand
				var along: float = r.size.x if horiz else r.size.y
				if along < 24.0:
					continue
				var p := _edge_point(r, d, 8.0)
				var out: Vector2 = p + d * 40.0
				if not tl.in_world(p) or not tl.in_world(out):
					continue
				if fr.is_free(p) or not fr.is_free(out):
					continue
				return {"index": k, "p": p, "dir": d, "rect": r}
	return null


## 沿 dir 的「入口」端（反向那一端）往里 inset、横向居中。
func _entry_point(r: Rect2, dir: Vector2, inset: float) -> Vector2:
	return _edge_point(r, -dir, inset)


## 沿 dir 的「出口」端往里 inset、横向居中。
func _edge_point(r: Rect2, dir: Vector2, inset: float) -> Vector2:
	if absf(dir.x) > 0.5:
		var x: float = (r.position.x + r.size.x - inset) if dir.x > 0.0 else (r.position.x + inset)
		return Vector2(x, r.position.y + r.size.y * 0.5)
	var y: float = (r.position.y + r.size.y - inset) if dir.y > 0.0 else (r.position.y + inset)
	return Vector2(r.position.x + r.size.x * 0.5, y)


## 截出 main.gd 里某个函数的正文（到下一个顶层 func 为止），**去掉整行注释**。
## 用于断言「虚化分支里没有调 X」这种只能看源码的事实 —— 注释里提到 X 不算调用。
func _func_body(src: String, fname: String) -> String:
	var at := src.find("func " + fname + "(")
	if at < 0:
		return ""
	var rest := src.substr(at)
	var nxt := rest.find("\nfunc ", 3)
	if nxt >= 0:
		rest = rest.substr(0, nxt)
	var keep: Array = []
	for line in rest.split("\n"):
		if line.strip_edges().begins_with("#"):
			continue
		keep.append(line)
	return "\n".join(PackedStringArray(keep))


# --- W：主循环接线（源码断言）----------------------------------------------
func _main_wiring() -> void:
	print("W 主循环接线（main.gd 不能被 -s preload，见文件头）")
	var src := FileAccess.get_file_as_string("res://scripts/main.gd")
	_ok(src.find("_process_phasing(delta, true)") >= 0, "空间轴虚化分支：four_way=true（四向）")
	_ok(src.find("_process_phasing(delta, false)") >= 0, "时间轴虚化分支：four_way=false（W/S 仍归时间轴）")
	_ok(src.find("tl.move_phased(dir * PLAYER_SPEED * delta)") >= 0,
		"虚化位移走 tl.move_phased()，速度与平时同一个 PLAYER_SPEED")
	_ok(src.find("push_in") < 0 and src.find("push_out") < 0,
		"main.gd 不再调 push_in / push_out（弹射入口已拆）")
	_ok(src.find("_phase_active") < 0 and src.find("_do_phase_step") < 0,
		"离散步子的状态机（_phase_active / _do_phase_step）已删干净")

	var body := _func_body(src, "_process_phasing")
	_ok(body != "", "main.gd 有 _process_phasing（虚化位移入口仍在）")
	_ok(body.find("_tick_footstep") < 0, "虚化分支里不调 _tick_footstep（穿墙没有脚步声）")
	for a in ["move_left", "move_right", "move_up", "move_down"]:
		_ok(body.find("\"%s\"" % a) >= 0, "虚化分支直接读四向动作 %s（与平时同一套 action）" % a)