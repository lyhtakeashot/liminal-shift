extends SceneTree

## 进门不抽搐门禁（2026-12-01 cam-jitter）：J1–J5。
##
## 用户实测：「学校 / 超市进门的时候会触发抽搐」。真因（lab/_jitter_probe.gd 实测）：
## 认下 lot 的那一帧 `_clamp_offset()` 一帧把 offset 搬到位 —— 学校东门单帧 621px、
## 超市南门单帧 372px，叠加 0.15s 黑幕 + 0.6s 缩放，看起来就是一下抽动。
## 修法：`camera_rig._track_clamped()` 限速逼近落点（每帧 ≤ FRAME_STEP=8px），
## 差值够小才逐位落定；`_go()` 那种一帧瞬移的「传送」不缓（否则逐位断言会被拖红）。
##
## 这里用**真实位移**（每帧 5px，与 PLAYER_SPEED 同速）走进学校和超市，逐帧记 offset：
##   J1 学校北门：整段单帧位移 ≤ 8px（改前最大 28px、东门 621px）；
##   J2 学校北门：没有「转了 8px 以上再掉头」的取景抖动（改前 14 次跳变）；
##   J3 超市南门：整段单帧位移 ≤ 8px（改前最大 372px）；
##   J4 进门落定后 offset **逐位**等于 `_clamp(跟随目标)`（限速不能留下残差）；
##   J5 传送（`_go()` 一帧横跨整幅图）仍然直接落位，不拖成慢速平移。
##
## 跑（headless 即可，全是相机状态，不取像素）：
##   cmd /c "lab\_run_one.cmd camera_jitter_check"
## 看末行 `CAMERA_JITTER_DONE fails=0 checks=N`。
##
## ⚠️ 相机 `set_process(false)` 后所有推进都由本测试给（`_step`），稳态可逐位复现。
## ⚠️ 只读 world_view 的公开方法 / 公开字段，不碰它的私有成员。

const VIEW := Vector2(1280, 720)
const TILE := 32.0
const STEP_PX := 5.0            # 与 main.gd 的 PLAYER_SPEED*delta（60fps）同速
const MAX_STEP := 8.0           # = camera_rig.FRAME_STEP
const EPS := 1e-3

const FRAME_A5 := 4             # a5_2026：school 与 market 都在这一帧

var fails := 0
var checks := 0

var inst: Node
var cam: Node2D
var world: Control
var tl


func _initialize() -> void:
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
		print("CAMERA_JITTER_DONE fails=99 checks=0")
		quit(0)
		return
	cam.set_process(false)

	# 学校北门（(18,18) 那道门，世界坐标学生入口），从门外往北走。
	# school pos = (896,1920)：门中心 = 896+18.5*32, 1920+18.5*32 = (1488, 2512)。
	await _j1_j2_school(Vector2(1488, 2688))
	# 超市南门 gate（(19..23,27)），从门外往北走。market pos = (2464,320)。
	await _j3_market(Vector2(3152, 1264))
	await _j5_teleport()

	print("CAMERA_JITTER_DONE fails=%d checks=%d" % [fails, checks])
	quit(0)


## 走进学校北门：5px/帧往北，走 200 帧（穿过门、进了教室一带）。
func _j1_j2_school(start: Vector2) -> void:
	var st: Dictionary = await _walk("school", start, Vector2(0, -STEP_PX), 200)
	var max_step := float(st["max_step"])
	var big_flip := float(st["big_flip"])
	var steps := int(st["steps"])
	var flips := int(st["flips"])
	var entered := bool(st["entered"])
	_ck("J1_SCHOOL_NO_BIG_STEP", entered and max_step <= MAX_STEP + EPS,
		"进门 %s；单帧最大位移=%.2fpx（上限 %.0f，改前 28.4/东门 621.7）%d 帧" % [
			"YES" if entered else "NO", max_step, MAX_STEP, steps])
	_ck("J2_SCHOOL_NO_REVERSAL", big_flip <= MAX_STEP + EPS,
		"反向最大幅度=%.2fpx（>%.0fpx 才算抖动）；>4px 的掉头 %d 次" % [
			big_flip, MAX_STEP, flips])
	await _j4_lands()


## 走进超市南门 gate：5px/帧往北，走 260 帧（南门 → 施工通道 → 营业大厅）。
func _j3_market(start: Vector2) -> void:
	var st: Dictionary = await _walk("market", start, Vector2(0, -STEP_PX), 260)
	var max_step := float(st["max_step"])
	var entered := bool(st["entered"])
	_ck("J3_MARKET_NO_BIG_STEP", entered and max_step <= MAX_STEP + EPS,
		"进门 %s；单帧最大位移=%.2fpx（上限 %.0f，改前 371.7）" % [
			"YES" if entered else "NO", max_step, MAX_STEP])


## 限速逼近必须收敛：静止后 offset 逐位等于 `_clamp(跟随目标)`。
func _j4_lands() -> void:
	await _step(240)                       # 静止 4s：8px/帧 足够走完任何一栋的取景差
	var target: Vector2 = tl.char_pos - VIEW * 0.5
	var want: Vector2 = cam.call("_clamp", target)
	var off: Vector2 = cam.get("offset")
	_ck("J4_OFFSET_LANDS", off.is_equal_approx(want),
		"offset=%s 落点=%s house=%s（逐位相等=%s）" % [
			str(off), str(want), str(world.get("interior_house")),
			str(off.is_equal_approx(want))])


## 传送（测试里 `_go()` 的写法：一帧横跨整幅图）仍然直接落位。
func _j5_teleport() -> void:
	tl.index = FRAME_A5
	tl.char_pos = Vector2(1488, 2512)      # 学校门厅（室内）
	inst.call("_refresh_all")
	await process_frame
	await _step(2)
	var before: Vector2 = cam.get("offset")
	tl.index = 3                            # 换一帧 → 直接传送到 market 附近
	tl.char_pos = Vector2(3152, 1264)
	inst.call("_refresh_all")
	await process_frame
	await _step(1)
	var after: Vector2 = cam.get("offset")
	# 传送那一帧允许大位移；关键是两帧之内就落定，不会拖着缓 90 帧。
	var target: Vector2 = tl.char_pos - VIEW * 0.5
	var want: Vector2 = cam.call("_clamp", target)
	var d := after - before
	_ck("J5_TELEPORT_SNAPS", d.length() > MAX_STEP and after.is_equal_approx(want),
		"传送单帧 %s；2 帧后 offset=%s 落点=%s" % [str(d), str(after), str(want)])


## 5px/帧真实走进 house_id，逐帧采样 offset。返回 {max_step, big_flip, steps, flips, entered}。
func _walk(house_id: String, start: Vector2, dirv: Vector2, frames: int) -> Dictionary:
	tl.index = FRAME_A5
	tl.char_pos = start
	inst.call("_refresh_all")
	await process_frame
	# 先让镜头在门外落定（否则「传送到起点」的追赶会被算成抽搐）
	await _step(120)

	var max_step := 0.0
	var big_flip := 0.0
	var steps := 0
	var flips := 0
	var entered := false
	var prev: Vector2 = cam.get("offset")
	var prev_d := Vector2.ZERO
	for i in frames:
		tl.char_pos = tl.char_pos + dirv
		inst.call("_refresh_all")
		await _step(1)
		var off: Vector2 = cam.get("offset")
		var d: Vector2 = off - prev
		steps += 1
		max_step = maxf(max_step, maxf(absf(d.x), absf(d.y)))
		# 反向 = 同一轴这一帧的走向和上一帧相反；幅度才是它有多「抽」
		if absf(d.x) > 4.0 and prev_d.x != 0.0 and signf(d.x) != signf(prev_d.x):
			flips += 1
			big_flip = maxf(big_flip, absf(d.x))
		if absf(d.y) > 4.0 and prev_d.y != 0.0 and signf(d.y) != signf(prev_d.y):
			flips += 1
			big_flip = maxf(big_flip, absf(d.y))
		if absf(d.x) > 0.5:
			prev_d.x = d.x
		if absf(d.y) > 0.5:
			prev_d.y = d.y
		prev = off
		if bool(world.call("is_interior")) and String(world.get("interior_house")) == house_id:
			entered = true
	return {
		"max_step": max_step, "big_flip": big_flip, "steps": steps,
		"flips": flips, "entered": entered,
	}


## 手动推帧：相机 set_process(false)，一帧 = 一次 cam._process(1/60) + 一次场景帧。
func _step(n: int) -> void:
	for i in n:
		cam.call("_process", 1.0 / 60.0)
		await process_frame


func _ck(name: String, ok: bool, detail: String) -> void:
	checks += 1
	if not ok:
		fails += 1
	print("%s %s  %s" % ["PASS" if ok else "FAIL", name, detail])