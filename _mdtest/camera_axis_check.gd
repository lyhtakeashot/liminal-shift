extends SceneTree

## 两条轴「取景中心」门禁 T1–T8（2026-11-30 camera-axis，任务书 docs/PROMPT-camera-axis-exec.md §5）。
##
## 验的是 camera_rig.gd 里取代 cam-settle 的那套东西：
##   · 切进时间轴（仅屋内）：`AXIS_SEC`（0.6s）**ease-out cubic** 到
##     `player_centered = target_pos - VIEWPORT/2`，**不夹取**（允许越出 lot），之后**定死**
##     —— 时间轴内切帧 / 推帧 offset 逐位不变；
##   · 切回空间轴（仅屋内）：同一条 0.6s 平滑到 `_clamp(player_centered)`，之后交回原跟随；
##     过渡中玩家一动（>1px）立刻取消；
##   · **户外**进/出时间轴与改前逐位相同（进 = 冻结、出 = 常规跟随），只改屋内这条路径。
##
## 时长与曲线都从脚本常量读（`AXIS_SEC` / `AXIS_EASE_POW`），断言里的帧数由 `AXIS_SEC`
## 现算（0.6s ⇒ 36 帧 @60fps），改常量不用再改这里的一堆魔法数。
##
## 为什么用**真实主场景**而不是裸 CameraRig：
##   ① 相机要读兄弟节点 WorldView 的 is_interior() / interior_lot_rect() / frame.id，
##      裸 rig 没有这些，「屋里 / 户外两条路径」根本分不出来；
##   ② T2/T3/T6 的「切帧时 offset 与坐标都不动」必须走 main 的真实入口 `_step_time()`；
##   ③ T7 要跟「改前公式」（`_edge_ease` + `_clamp` + FOLLOW）逐位对表，也得有真场景。
##
## 相机自身的 `_process` 关掉，全部按固定 1/60 手动步进：时长只由 AXIS_SEC 决定，
## 断言不依赖真实帧率（与 camera_band_check 的「真跑 300 帧」同一哲学）。
## 缓动走的是 `_axis_t += delta` 累加，所以「第几帧到位」只用来卡 0.6s≈36 帧的边界，
## 曲线形状交给位移比例采样（0.15s / 0.30s 两个采样点）去卡。
##
## 跑法（工作目录 = 项目根）：
##   cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/camera_axis_check.gd"
## 末行：CAMERA_AXIS_DONE fails=<n> checks=<m>
##
## 场景坐标（全部由 data/frames.json + _ref/houses/houses_data.json 实测，不是估的）：
##   · mill_a2（A2 1951）lot 576×416 @(1536,512)：两轴都塞不下视口 ⇒ 空间轴镜头钉在 lot 中心
##     (1184,360)；而玩家正中是 (1150,440) —— 两者差 114px，T1/T8 就靠这个差证明「没夹取」
##   · mill_a3（A3 1976）lot 576×544 @(1536,512)：切帧后 lot 变了（旧 cam-settle 的病灶），
##     时间轴里必须一格不动（T2）
##   · market（A4/A5）lot 1344×896 @(2464,320)：比视口大 ⇒ 空间轴镜头能真的跟着玩家滑，
##     T5 的「取消后开始跟人」在这个 lot 上才看得出来

const VIEW := Vector2(1280, 720)
const DT := 1.0 / 60.0

## 磨坊屋内：mill_a2 / mill_a3 的 wings[0] = (0,0,15,11) ⇒ x 1536..2048、y 512..896。
const P_MILL_IN := Vector2(1790, 800)
## 户外：离四栋房子都远（interior_dark_check 同款取样点）。
const P_OUT := Vector2(2400, 1800)
## market 屋内（A4/A5）：lot x 2464..3808、y 320..1216。
const P_MARKET := Vector2(3140, 880)
const P_MARKET_4 := Vector2(3144, 880)   # 过渡中把玩家推移 4px（T5 的取消条件）

var fails := 0
var checks := 0
var inst: Node
var tl
var cam: Node2D
var world: Control
var FOLLOW := 9.0
var AXIS_SEC := 0.0
var AXIS_EASE_POW := 0.0


func _initialize() -> void:
	# autoload 要等脚本编译后注册，先过一帧再 load（同 interior_dark_check）。
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	inst = scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame

	tl = inst.get("tl")
	cam = inst.get_node("CameraRig")
	world = inst.get_node("CameraRig/WorldView")
	if tl == null or cam == null or world == null:
		print("SCENE_BROKEN tl=%s cam=%s world=%s" % [str(tl), str(cam), str(world)])
		print("CAMERA_AXIS_DONE fails=99 checks=0")
		quit(0)
		return

	# 相机不再自己跑：下面全部按固定 1/60 手动步进。
	cam.set_process(false)
	var cmap: Dictionary = cam.get_script().get_script_constant_map()
	FOLLOW = float(cmap.get("FOLLOW", -1.0))
	AXIS_SEC = float(cmap.get("AXIS_SEC", -1.0))
	AXIS_EASE_POW = float(cmap.get("AXIS_EASE_POW", -1.0))
	print("AXIS_SEC=%.2f AXIS_EASE_POW=%.1f FOLLOW=%.1f VIEW=%s WORLD=%s 进=出=%d 帧@60fps" % [
		AXIS_SEC, AXIS_EASE_POW, FOLLOW, str(VIEW), str(tl.world_size),
		int(round(AXIS_SEC * 60.0))])
	# cam-settle 那套必须**整套删干净**：常量、状态、函数一个都不该留。
	print("CLEAN settle_const=%s settle_state=%s detect_settle=%s read_frame_id=%s" % [
		str(cmap.has("SETTLE_SEC") or cmap.has("SETTLE_MIN_PX")),
		str(cam.get("settle_t") != null), str(cam.has_method("_detect_settle")),
		str(cam.has_method("_read_frame_id"))])

	_run_t1_t2_t3_t6_t8()
	_run_t4_exit()
	_run_t5_cancel()
	_run_t7_outdoor()

	print("CAMERA_AXIS_DONE fails=%d checks=%d" % [fails, checks])
	quit(1 if fails > 0 else 0)


# ───────────────── T1 / T2 / T3 / T6 / T8：屋内，切进时间轴并切帧 ─────────────────

## 屋内（磨坊 a2）切进时间轴 → 0.25s 到玩家正中并定死 → 切帧/推帧一格不动。
func _run_t1_t2_t3_t6_t8() -> void:
	_place(1, P_MILL_IN)                  # mill_a2（A2 1951）
	_step(200)                            # 空间轴收敛（FOLLOW=9 ⇒ 早就到位）
	var space_off: Vector2 = cam.get("offset")
	var lot_a2: Rect2 = world.call("interior_lot_rect")
	var want := P_MILL_IN - VIEW * 0.5     # 玩家为视角中心

	tl.toggle_axis()                       # SPACE → TIME：main._on_axis_changed → set_time_mode(true)
	var t_start := float(cam.get("_axis_t"))
	var out_flag := bool(cam.get("_axis_out"))
	var dur := float(cam.get("_axis_dur"))
	var in_time := bool(cam.get("time_mode"))

	var from: Vector2 = cam.get("_axis_from")
	var to: Vector2 = cam.get("_axis_to")
	var span := (to - from).length()

	# 逐帧采样到「逐位落在终点」为止：记 0.15s / 0.30s 两个位移比例，卡曲线形状。
	# ease-out cubic：e = 1-(1-k)^3 ⇒ k=0.25 → 0.578、k=0.50 → 0.875、k=1 → 1（先快后慢）。
	# （smoothstep 在 k=0.5 才是 0.5，这两个采样点就是用来把两种曲线区分开的。）
	var landed := -1
	var r15 := -1.0
	var r30 := -1.0
	var stable := true
	for i in 90:
		_step(1)
		var off: Vector2 = cam.get("offset")
		var r := 0.0 if span <= 0.0 else (off - from).length() / span
		if i == 8:
			r15 = r                       # 第 9 帧 ≈ 0.15s（k≈0.25）
		if i == 17:
			r30 = r                       # 第 18 帧 ≈ 0.30s（k≈0.50）
		if landed < 0:
			if off == to:
				landed = i + 1
		elif off != to:
			stable = false
	var want_e15 := 1.0 - pow(1.0 - 0.25, AXIS_EASE_POW)
	var want_e30 := 1.0 - pow(1.0 - 0.50, AXIS_EASE_POW)
	var frames := int(round(AXIS_SEC * 60.0))
	var off_end: Vector2 = cam.get("offset")
	_ck("T1", in_time and t_start == 0.0 and not out_flag and is_equal_approx(dur, AXIS_SEC) \
			and landed >= frames and landed <= frames + 2 \
			and absf(off_end.x - want.x) <= 0.5 and absf(off_end.y - want.y) <= 0.5 \
			and absf(r15 - want_e15) <= 0.03 and absf(r30 - want_e30) <= 0.03 \
			and r15 < r30 and r30 < 1.0 and stable,
		"ENTER %.2fs ease-out-cubic space_off=%s want=%s from=%s 到位=%d 帧(%.2fs=%d 帧) r(0.15s)=%.3f/%.3f r(0.30s)=%.3f/%.3f bitwise_stable=%s dur=%.2f pow=%.1f" % [
			AXIS_SEC, str(space_off), str(want), str(from), landed, AXIS_SEC, frames,
			r15, want_e15, r30, want_e30, str(stable), dur, AXIS_EASE_POW])

	# ── T8：屋内时间轴的 offset 允许越出 lot（证明「不夹取」而不是被夹回 lot 内）──
	var off_now: Vector2 = cam.get("offset")
	var lot_now: Rect2 = world.call("interior_lot_rect")
	var clamp_want: Vector2 = cam.call("_clamp", want)
	var clamp_gap := _sum_abs(clamp_want - want)
	_ck("T8", absf(off_now.x - want.x) <= 0.5 and absf(off_now.y - want.y) <= 0.5 \
			and not _in_lot(off_now, lot_now) and clamp_gap >= 1.0,
		"UNCLAMPED offset=%s player_centered=%s in_lot=%s lot=%s clamp(player_centered)=%s 夹取会挪 %.1fpx" % [
			str(off_now), str(want), str(_in_lot(off_now, lot_now)), str(lot_now),
			str(clamp_want), clamp_gap])

	# ── T2：时间轴内切帧（mill a2→a3，lot 变了）当帧 offset 逐位相等 ──
	var pre_cut: Vector2 = cam.get("offset")
	var pre_pos: Vector2 = tl.char_pos
	inst.call("_step_time", 1)             # 真实入口：室内推时间轴，坐标一像素不动
	world.call("refresh_interior")         # 真实游戏里这一步由 WorldView._process 做（晚一帧）
	_step(1)
	var cut_off: Vector2 = cam.get("offset")
	var lot_a3: Rect2 = world.call("interior_lot_rect")
	_ck("T2", cut_off.x == pre_cut.x and cut_off.y == pre_cut.y,
		"CUT_FRAME_OFFSET_STILL pre=%s cut=%s bitwise=%s frame=%s lot_a2=%s lot_a3=%s" % [
			str(pre_cut), str(cut_off), str(cut_off == pre_cut),
			String(world.get("frame").id), str(lot_a2), str(lot_a3)])

	# ── T3 / T6：连推 3 帧（a3→a2→a3→a2），offset 全程逐位不变，坐标零位移 ──
	var offs: Array = []
	var pos_ok := true
	var interior_ok := true
	for i in 3:
		inst.call("_step_time", -1 if i % 2 == 0 else 1)
		world.call("refresh_interior")
		if (tl.char_pos as Vector2).distance_to(pre_pos) > 1e-6:
			pos_ok = false
		if not bool(world.call("is_interior")):
			interior_ok = false
		_step(1)
		offs.append(cam.get("offset"))
	var same := true
	for v: Vector2 in offs:
		if v != pre_cut:
			same = false
	_ck("T3", same, "PUSH_3_FRAMES pre_cut=%s pushed=%s bitwise_all_same=%s" % [
		str(pre_cut), str(offs), str(same)])
	var drift := (tl.char_pos as Vector2).distance_to(pre_pos)
	_ck("T6", pos_ok and drift <= 1e-6 and interior_ok,
		"CHAR_POS_FROZEN 0.000000 ≤1e-6 ⇒ pos_ok=%s drift=%.6f 全程仍在屋内=%s pos=%s" % [
			str(pos_ok), drift, str(interior_ok), str(tl.char_pos)])


# ───────────────── T4：切回空间轴，0.6s 平移回房屋中心 ─────────────────

## 承接 T3 的状态（mill 屋内 + 时间轴，a2）。切回 SPACE：目标 = `_clamp(player_centered)`。
## 与进轴同一条 `AXIS_SEC`（进/出对称），帧数由常量现算，不再写死 27。
func _run_t4_exit() -> void:
	var frozen: Vector2 = cam.get("offset")
	var want: Vector2 = cam.call("_clamp", (tl.char_pos as Vector2) - VIEW * 0.5)
	var d0 := _sum_abs(frozen - want)
	tl.toggle_axis()                       # TIME → SPACE
	var t_start := float(cam.get("_axis_t"))
	var is_out := bool(cam.get("_axis_out"))
	var dur := float(cam.get("_axis_dur"))
	var frames := int(round(AXIS_SEC * 60.0))

	var ds: Array = []
	var guard := 0
	while float(cam.get("_axis_t")) >= 0.0 and guard < 90:
		guard += 1
		_step(1)
		ds.append(_sum_abs((cam.get("offset") as Vector2) - want))
	var mono := true
	for i in range(1, ds.size()):
		if float(ds[i]) > float(ds[i - 1]) + 1e-9:
			mono = false
	var end_off: Vector2 = cam.get("offset")
	var closed := float(cam.get("_axis_t")) < 0.0
	var after := 0.0
	_step(30)                              # 交回常规跟随之后：本 lot 比视口小 ⇒ 仍钉在中心
	after = _sum_abs((cam.get("offset") as Vector2) - want)
	_ck("T4", t_start == 0.0 and is_out and is_equal_approx(dur, AXIS_SEC) and mono and closed \
			and ds.size() >= frames and ds.size() <= frames + 2 \
			and absf(end_off.x - want.x) <= 0.5 and absf(end_off.y - want.y) <= 0.5 \
			and float(ds[0]) >= d0 * 0.9 and after <= 0.5,
		"EXIT %.2fs→clamp(player_centered) from=%s want=%s d0=%.1f 用 %d 帧(%.2fs=%d 帧) seq[0..3]=%s..%s mono=%s end=%s closed=%s +30f=%.1f dur=%.2f" % [
			AXIS_SEC, str(frozen), str(want), d0, ds.size(), AXIS_SEC, frames,
			str(ds[0]), str(ds[3]), str(mono), str(end_off), str(closed), after, dur])


# ───────────────── T5：过渡中玩家一动（>1px）立刻取消 ─────────────────

## market 屋内（lot 比视口大 ⇒ 镜头能滑）：切进时间轴 → 切回空间轴 → 过渡中推 4px ⇒ 取消。
func _run_t5_cancel() -> void:
	_place(3, P_MARKET)                    # market a4（A4 2001）
	_step(200)
	tl.toggle_axis()                       # → TIME
	_step(int(round(AXIS_SEC * 60.0)) + 9)  # 0.6s = 36 帧，多走 9 帧确保入轴过渡已收尾
	var entry_done := float(cam.get("_axis_t")) < 0.0
	var in_time_off: Vector2 = cam.get("offset")
	tl.toggle_axis()                       # → SPACE（同 0.6s）
	_step(5)
	var mid_t := float(cam.get("_axis_t"))
	var mid_off: Vector2 = cam.get("offset")
	# 玩家推 4px：>1px ⇒ 立刻取消，本帧就交回常规跟随
	tl.char_pos = P_MARKET_4
	cam.call("set_target", P_MARKET_4)
	world.call("refresh_interior")
	inst.call("_refresh_all")
	_step(1)
	var after_t := float(cam.get("_axis_t"))
	var after_off: Vector2 = cam.get("offset")
	_step(60)
	var end_off: Vector2 = cam.get("offset")
	var want: Vector2 = cam.call("_clamp", P_MARKET_4 - VIEW * 0.5)
	_ck("T5", entry_done and mid_t >= 0.0 and after_t < 0.0 and after_off != mid_off \
			and absf(end_off.x - want.x) <= 0.5 and absf(end_off.y - want.y) <= 0.5 \
			and absf(want.x - cam.call("_clamp", P_MARKET - VIEW * 0.5).x) >= 1.0,
		"CANCEL time_off=%s entry_done=%s mid(5f)=%s t=%.2f → +4px ⇒ t=%.2f offset=%s → 60f 落点=%s 活目标=%s" % [
			str(in_time_off), str(entry_done), str(mid_off), mid_t, after_t,
			str(after_off), str(end_off), str(want)])


# ───────────────── T7：户外，进/出时间轴与改前逐位相同 ─────────────────

## 户外（a1）：切时间轴 = 冻结当下 offset（不进过渡），切回 = 常规跟随（不进过渡）。
## 逐帧跟「改前公式」对表：offset = lerp(cur, legacy_target, clamp(dt*FOLLOW,0,1)) → _clamp。
func _run_t7_outdoor() -> void:
	_place(0, P_OUT)                       # A1 1946
	_step(200)
	var space_off: Vector2 = cam.get("offset")
	var inside0 := bool(world.call("is_interior"))
	tl.toggle_axis()                       # → TIME
	var enter_t := float(cam.get("_axis_t"))
	_step(30)
	var frozen_off: Vector2 = cam.get("offset")
	var frozen_same := frozen_off.x == space_off.x and frozen_off.y == space_off.y
	var frozen_kept := frozen_off.x == (cam.get("frozen_offset") as Vector2).x \
		and frozen_off.y == (cam.get("frozen_offset") as Vector2).y
	tl.toggle_axis()                       # → SPACE
	var out_t := float(cam.get("_axis_t"))
	var same := 0
	var bad: Array = []
	for i in 10:
		var exp := _legacy_next()
		_step(1)
		var got: Vector2 = cam.get("offset")
		if got.x == exp.x and got.y == exp.y:
			same += 1
		elif bad.size() < 3:
			bad.append("want %s got %s" % [str(exp), str(got)])
	_ck("T7", not inside0 and enter_t < 0.0 and frozen_same and frozen_kept and out_t < 0.0 \
			and same == 10,
		"OUTDOOR enter_offset=%s frozen_after_30f=%s bitwise_same=%s enter_t=%.1f out_t=%.1f legacy_eq=%d/10 %s" % [
			str(space_off), str(frozen_off), str(frozen_same), enter_t, out_t, same, str(bad)])


# ────────────────────────────── 工具 ──────────────────────────────

## 改前（HEAD 0d86574）的常规分支：target = time_mode ? frozen_offset : _edge_ease(center)，
## offset = lerp(target, clamp(dt*FOLLOW,0,1))，再 _clamp()。逐位复算 ⇒ 户外没被动过的硬证据。
func _legacy_next() -> Vector2:
	var cur: Vector2 = cam.get("offset")
	var target: Vector2
	if bool(cam.get("time_mode")):
		target = cam.get("frozen_offset")
	else:
		target = cam.call("_edge_ease", (tl.char_pos as Vector2) - VIEW * 0.5)
	var t := clampf(DT * FOLLOW, 0.0, 1.0)
	return cam.call("_clamp", cur.lerp(target, t))


## 摆站位：写帧 + 坐标 → 重算 WorldView（真实游戏里这一步在 WorldView._process）→ 同步 target。
## 直接写 `tl.index` 不会走 step_time，phasing 会留着上一条用例的状态（与真实游戏不符），
## 这里照着 step_time 的判据手动补一次。
func _place(frame_idx: int, pos: Vector2) -> void:
	tl.index = frame_idx
	tl.char_pos = pos
	if bool(tl.call("solid_free", pos)):
		tl.call("exit_phasing")
	else:
		tl.call("enter_phasing")
	inst.call("_refresh_all")
	world.call("refresh_interior")
	cam.call("set_target", pos)


## 手动步进相机（相机已 set_process(false)）。
func _step(n: int) -> void:
	for _i in n:
		cam.call("_process", DT)


func _sum_abs(v: Vector2) -> float:
	return absf(v.x) + absf(v.y)


## 独立算「这个 offset 是不是本 lot 的合法落点」（不复用 camera_rig 的夹取代码）。
func _in_lot(o: Vector2, lot: Rect2) -> bool:
	var lo := lot.position
	var sz := lot.size
	var xok := false
	if sz.x > VIEW.x:
		xok = o.x >= lo.x - 0.5 and o.x <= lo.x + sz.x - VIEW.x + 0.5
	else:
		xok = absf(o.x - (lo.x + sz.x * 0.5 - VIEW.x * 0.5)) <= 0.5
	var yok := false
	if sz.y > VIEW.y:
		yok = o.y >= lo.y - 0.5 and o.y <= lo.y + sz.y - VIEW.y + 0.5
	else:
		yok = absf(o.y - (lo.y + sz.y * 0.5 - VIEW.y * 0.5)) <= 0.5
	return xok and yok


func _ck(name: String, ok: bool, detail: String) -> void:
	checks += 1
	if not ok:
		fails += 1
	print("%s %s  %s" % ["PASS" if ok else "FAIL", name, detail])