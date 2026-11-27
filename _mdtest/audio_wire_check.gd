extends SceneTree

## A1 门禁（任务书 docs/PROMPT-audio-wire-exec.md §3）：音效 8 个落点 + 语音 28 条归一化
## + 旁听字幕逐行配音。
## H2（docs/PROMPT-hearsay-v2-exec.md §3）改了两处：
##   · 旁听改成「按 E 才开腔」，A1-5/6/7 在进半径后显式 `interact()` 一次（旧的不按也响是旧语义）；
##   · 新增 **V3**：28 条语音的 `fmt` 必须全部是 1（16bit PCM），不再是 3（QOA 有损）。
## H3（docs/PROMPT-hearsay-v3-exec.md §7）又改了 A1-5/6/7 的驱动方式：
##   · 一次只出一句，**不会再自动往下播** → 想看到第 2 行必须显式 `advance()`；
##   · 正常看完最后一行也收尾（voice_stopped 计 1 次），A1-5 的 stops 期望从 0 改成 1。
##
## 跑法（headless，无声卡；不要用 `AudioStreamPlayer.playing` 判，headless 下不可靠）：
##   godot --headless --path . -s res://_mdtest/audio_wire_check.gd
## 输出末行：AUDIO_WIRE_CHECK_DONE fails=N warns=N
##
## ⚠️ 本脚本特意用 `_init` → `call_deferred("_run")` → `await process_frame`：
## autoload（`Aud`）是在 `-s` 脚本加载**之后**才注册的，`_init` 里拿不到它。
## 这也是为什么 timeline.gd / ending_outro.gd 里不能写 `Aud.play(...)`：它们的发声回调
## 由 main.gd 注入 —— 本脚本 preload 这两个文件时同样处于「autoload 还没注册」的时刻。
##
## A1-5/6/7 用**替身**：字幕照常跑，`play_voice/stop_voice` 换成只记调用的 FakeAud
## （duck typing，接线方式和 main.gd 里一模一样：接 signal → 调替身）。

const Timeline = preload("res://scripts/timeline.gd")
const Hearsay = preload("res://scripts/hearsay.gd")

const FRAMES_PATH := "res://data/frames.json"
const SFX_KEYS := [
	"step_1", "step_2", "shift_fwd", "shift_back",
	"axis", "collect", "ui_toggle", "ending",
]
const VOICE_SCENES := [
	"a1_bang", "a2_well", "a2_field", "a3_field", "a4_site", "a4_field", "a5_road",
]
const VOICE_LINES := 4
const TARGET_PEAK := 0.85
const PEAK_SPREAD_MAX_DB := 3.0

var _fails := 0
var _warns := 0


## 假 tl：hearsay 只读 axis / char_pos / current().id 三样。
class FakeFrame:
	var id := ""


class FakeTl:
	var axis := 0
	var char_pos := Vector2.ZERO
	var frame_id := ""
	var frames: Dictionary = {}

	func current() -> FakeFrame:
		var f := FakeFrame.new()
		f.id = frame_id
		return f


## 假 Aud：只记调用次数与顺序（任务书 §3 的「duck typing 替身」）。
class FakeAud:
	var voice: Array = []      # [[scene, line], ...]
	var stops := 0
	var sfx: Array = []

	func play(key: String) -> void:
		sfx.append(key)

	func play_voice(scene: String, line: int) -> void:
		voice.append([scene, line])

	func stop_voice() -> void:
		stops += 1


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	# autoload 要等一帧才在 root 下
	await process_frame
	await process_frame

	var aud := root.get_node_or_null("Aud")
	if aud == null:
		_fail("Aud", "autoload 不在 /root 下，后面全部没法测")
		_finish()
		return

	var zones := _read_zones()

	print("AUDIO_WIRE_CHECK begin")
	print("  godot=%s headless_audio_server=%s" % [
		Engine.get_version_info()["string"], AudioServer.get_output_device_list().size()])

	_chk_a1_1(aud)
	_chk_a1_2(aud)
	_chk_a1_3(aud)
	_chk_a1_4(zones)
	var a1 := _pick_zone(zones, "a1_1926", 0)
	_chk_a1_5(a1)
	_chk_a1_6(a1)
	_chk_a1_7(a1)
	_chk_a1_8()
	_chk_v3(aud)

	_wire_report(aud)

	_finish()


# ---- A1-1 -----------------------------------------------------------------
# 28 条语音全部加载得到，missing 为空。
func _chk_a1_1(aud: Node) -> void:
	var rc: Dictionary = aud.call("voice_ready_check")
	var loaded := int(rc.get("loaded", -1))
	var missing: Array = rc.get("missing", [])
	var peaks: Dictionary = rc.get("peaks", {})
	var ok := loaded == 28 and missing.is_empty() and peaks.size() == 28
	_ok(ok, "A1-1 voice_ready_check loaded=%d (期望 28) missing=%s peaks=%d bus=%d"
		% [loaded, str(missing), peaks.size(), int(rc.get("bus", -1))])


# ---- A1-2 -----------------------------------------------------------------
# 归一化后 28 条峰值差 ≤ 3dB（改前 15.00dB）。
func _chk_a1_2(aud: Node) -> void:
	var peaks: Dictionary = aud.call("voice_ready_check").get("peaks", {})
	if peaks.is_empty():
		_fail("A1-2", "peaks 为空（A1-1 先挂了）")
		return
	var lo := INF
	var hi := 0.0
	var nlo := INF
	var nhi := 0.0
	var worst_key := ""
	var worst_peak := 0.0
	for key in peaks:
		var e: Dictionary = peaks[key]
		var p := float(e.get("peak", 0.0))
		var n := float(e.get("norm", 0.0))
		if p < lo:
			lo = p
		if p > hi:
			hi = p
			worst_key = String(key)
			worst_peak = p
		nlo = minf(nlo, n)
		nhi = maxf(nhi, n)
	var before_db := linear_to_db(hi / maxf(lo, 1e-9))
	var after_db := linear_to_db(nhi / maxf(nlo, 1e-9))
	_ok(after_db <= PEAK_SPREAD_MAX_DB,
		"A1-2 peak spread before=%.2fdB after=%.2fdB (阈值 %.1fdB) peak_min=%.4f(%s) peak_max=%.4f(%s) norm=[%.4f..%.4f] target=%.2f"
		% [before_db, after_db, PEAK_SPREAD_MAX_DB, lo, _who_has(peaks, lo),
			hi, worst_key, nlo, nhi, float(aud.call("voice_ready_check").get("target", 0.0))])
	# 归一化是不是真按「峰值 × 增益」算的：抽查一条最轻的
	var e0: Dictionary = peaks["a2_well_0"]
	_ok(absf(float(e0["peak"]) * float(e0["gain"]) - TARGET_PEAK) <= 0.001,
		"A1-2 a2_well_0 peak=%.6f gain=%.4f → norm=%.6f (期望 %.2f)"
		% [float(e0["peak"]), float(e0["gain"]), float(e0["peak"]) * float(e0["gain"]),
			TARGET_PEAK])


func _who_has(peaks: Dictionary, v: float) -> String:
	for k in peaks:
		if absf(float((peaks[k] as Dictionary)["peak"]) - v) <= 0.000001:
			return String(k)
	return "?"


# ---- A1-3 -----------------------------------------------------------------
# 8 个基础 SFX key 全部在 Aud._sfx 里（F5 之后总数是 11：多三个脚步材质档）。
# 断言用「>= 8 且 8 个基础 key 一个不少」，不钉死总数，否则每加一个音效就红。
func _chk_a1_3(aud: Node) -> void:
	var sfx: Dictionary = aud.get("_sfx")
	var miss: Array = []
	for k in SFX_KEYS:
		if not sfx.has(k):
			miss.append(k)
	_ok(miss.is_empty() and sfx.size() >= SFX_KEYS.size(),
		"A1-3 SFX keys present %d/%d (total=%d) missing=%s"
		% [SFX_KEYS.size() - miss.size(), SFX_KEYS.size(), sfx.size(), str(miss)])


# ---- A1-4 -----------------------------------------------------------------
# 7 条 zone 的 scene 键全部存在，且恰好是那 7 个合法值。
func _chk_a1_4(zones: Array) -> void:
	var got: Array = []
	var no_scene: Array = []
	for z in zones:
		var sc := String((z as Dictionary).get("scene", ""))
		if sc == "":
			no_scene.append("%s/%s" % [z["frame"], z["who"]])
		got.append(sc)
	var want := VOICE_SCENES.duplicate()
	var g := got.duplicate()
	g.sort()
	var w := want.duplicate()
	w.sort()
	var ok := zones.size() == 7 and no_scene.is_empty() and g == w
	_ok(ok, "A1-4 zones=%d scenes=%s missing=%s" % [zones.size(), str(got), str(no_scene)])


# ---- A1-5 -----------------------------------------------------------------
# 进 zone 半径 → 一次一句：每次 advance() 才 emit 下一句，顺序与次数都对。
func _chk_a1_5(z: Dictionary) -> void:
	if z.is_empty():
		_fail("A1-5", "找不到 a1_1926 的第一条 zone")
		return
	var fa := FakeAud.new()
	var h = Hearsay.new()
	h.line_started.connect(Callable(fa, "play_voice"))
	h.voice_stopped.connect(Callable(fa, "stop_voice"))
	var tl := FakeTl.new()
	tl.frame_id = String(z["frame"])
	tl.char_pos = z["at"]
	for i in 60:                     # H2：进半径先站着不按，应该是安静的
		h.update(tl)
	var idle := fa.voice.size()
	h.interact()                     # H2：按 E 才开腔
	# H3：一次一句 —— 不动 advance() 就永远停在第 0 行，所以这里显式推进到底。
	var steps := 0
	while h.is_open() and steps < 4000:
		if h.state_name() == "WAIT":
			h.advance()
		else:
			h.update(tl)
		steps += 1
	var want: Array = []
	for i in VOICE_LINES:
		want.append([String(z["scene"]), i])
	_ok(idle == 0 and fa.voice == want and fa.stops == 1 and not h.is_open(),
		"A1-5 idle_before_E=%d line_started=%s (期望 %s) stops=%d lines_in_zone=%d steps=%d"
		% [idle, str(fa.voice), str(want), fa.stops, (z["lines"] as Array).size(), steps])
	h.free()


# ---- A1-6 -----------------------------------------------------------------
# 出到第 2 行时走出半径 → stop_voice 一次，且不再 emit。
func _chk_a1_6(z: Dictionary) -> void:
	if z.is_empty():
		_fail("A1-6", "找不到 a1_1926 的第一条 zone")
		return
	var fa := FakeAud.new()
	var h = Hearsay.new()
	h.line_started.connect(Callable(fa, "play_voice"))
	h.voice_stopped.connect(Callable(fa, "stop_voice"))
	var tl := FakeTl.new()
	tl.frame_id = String(z["frame"])
	tl.char_pos = z["at"]
	h.update(tl)                     # 进半径：只提示
	var took := bool(h.interact())   # H2：按 E 才开腔
	# H3：第 2 行要按一次继续才会出现（不再自动往下播）
	var guard := 0
	while fa.voice.size() < 2 and guard < 400:
		if h.state_name() == "WAIT":
			h.advance()
		else:
			h.update(tl)
		guard += 1
	var at_two := fa.voice.size()
	# 走出半径（远到任何 zone 的 radius 之外），再空转 20 帧
	tl.char_pos = Vector2(-5000, -5000)
	for i in 20:
		h.update(tl)
	_ok(took and at_two == 2 and fa.stops == 1 and fa.voice.size() == 2,
		"A1-6 took_E=%s emitted_before_exit=%d stops=%d emitted_after_exit=%d showing=%s"
		% [str(took), at_two, fa.stops, fa.voice.size(), str(h.is_showing())])
	h.free()


# ---- A1-7 -----------------------------------------------------------------
# 切时间轴 → stop_voice 一次，之后不 emit。
func _chk_a1_7(z: Dictionary) -> void:
	if z.is_empty():
		_fail("A1-7", "找不到 a1_1926 的第一条 zone")
		return
	var fa := FakeAud.new()
	var h = Hearsay.new()
	h.line_started.connect(Callable(fa, "play_voice"))
	h.voice_stopped.connect(Callable(fa, "stop_voice"))
	var tl := FakeTl.new()
	tl.frame_id = String(z["frame"])
	tl.char_pos = z["at"]
	h.update(tl)                      # 进半径：只提示
	var took := bool(h.interact())    # H2：按 E 才开腔
	# H3：同样要按一次继续才到第 2 行
	var guard := 0
	while fa.voice.size() < 2 and guard < 400:
		if h.state_name() == "WAIT":
			h.advance()
		else:
			h.update(tl)
		guard += 1
	var before := fa.voice.size()
	tl.axis = Timeline.Axis.TIME          # SHIFT 切到时间轴
	for i in 60:
		h.update(tl)
	_ok(took and before == 2 and fa.stops == 1 and fa.voice.size() == before,
		"A1-7 took_E=%s emitted_before_axis=%d stops=%d emitted_after_axis=%d (axis=TIME)"
		% [str(took), before, fa.stops, fa.voice.size()])
	h.free()


# ---- A1-8 -----------------------------------------------------------------
# 每个 SFX key 在 scripts/*.gd 里的 `Aud.play("<key>")` 文本 ≥1（防「写了但没接」），
# 外加：三处注入（timeline 推帧 / 收束音 / 旁听配音）确实连上了。
func _chk_a1_8() -> void:
	var srcs := _read_scripts()
	var missing: Array = []
	var where: Array = []
	for k in SFX_KEYS:
		# F5 之后 step_1/step_2 是遗留 key（表里还在、运行时已不走），脚步由上面
		# 的 step_grass/step_path/step_field 动态分支覆盖，这里跳过不判字面量。
		if k == "step_1" or k == "step_2":
			continue
		var needle := 'Aud.play("%s")' % k
		var n := 0
		var files: Array = []
		for f in srcs:
			for line in String(srcs[f]).split("\n"):
				if line.strip_edges().begins_with("#"):
					continue
				if line.find(needle) >= 0:
					n += 1
					if not files.has(f):
						files.append(f)
		if n < 1:
			missing.append(k)
		where.append("%s@%s" % [k, ",".join(PackedStringArray(files))])

	var main_src := String(srcs.get("main.gd", ""))
	# F5：脚步不再走字面量 `Aud.play("step_1")`，改成 `Aud.play(key, ...)` 动态选材质
	# （key 由 Aud.footstep_key 按脚下形状算）。所以三个材质 key 用动态口径验：
	# ①表里真有这三个 key ②main.gd 里确实按变量播放。
	var step_keys := ["step_grass", "step_path", "step_field"]
	for k in step_keys:
		var in_table := false
		for f in srcs:
			if String(srcs[f]).find('"%s"' % k) >= 0:
				in_table = true
				break
		if not in_table:
			missing.append(k)
		where.append("%s@(动态选材质)" % k)
	if not main_src.contains("Aud.play(key"):
		missing.append("Aud.play(key<动态脚步>)")
	var hooks := {
		"tl.sfx_fwd = _sfx_shift_fwd": main_src.contains("tl.sfx_fwd = _sfx_shift_fwd"),
		"tl.sfx_back = _sfx_shift_back": main_src.contains("tl.sfx_back = _sfx_shift_back"),
		"outro.sfx = _sfx_ending": main_src.contains("outro.sfx = _sfx_ending"),
		"hearsay.line_started.connect": main_src.contains("hearsay.line_started.connect"),
		"hearsay.voice_stopped.connect": main_src.contains("hearsay.voice_stopped.connect"),
		"Aud.play_voice(": main_src.contains("Aud.play_voice("),
		"Aud.stop_voice(": main_src.contains("Aud.stop_voice("),
	}
	var dead: Array = []
	for k in hooks:
		if not bool(hooks[k]):
			dead.append(k)
	_ok(missing.is_empty() and dead.is_empty(),
		"A1-8 call_sites=%s missing=%s unwired_hooks=%s" % [str(where), str(missing), str(dead)])


# ---- V3（H2）----------------------------------------------------------------
# 28 条语音的导入格式必须全部是 16bit PCM（fmt==1）。
# 改前是 QOA（fmt==3，compress/mode=2）—— 有损，语音最容易出金属味/预回声。
# 顺带报 data 字节 / 时长，用「每帧 2 字节」自证真的是 PCM，而不是「设置改了但没重导」。
func _chk_v3(aud: Node) -> void:
	var peaks: Dictionary = aud.call("voice_ready_check").get("peaks", {})
	var bad: Array = []
	var lens: Dictionary = {}
	var min_len := 1e9
	var max_len := 0.0
	var total_len := 0.0
	for k in peaks:
		var p: Dictionary = peaks[k]
		var fm := int(p.get("fmt", -1))
		if fm != 1:
			bad.append("%s=%d" % [k, fm])
		var ln := float(p.get("len", 0.0))
		lens[k] = ln
		min_len = minf(min_len, ln)
		max_len = maxf(max_len, ln)
		total_len += ln
	if peaks.size() == 0:
		min_len = 0.0
	_ok(peaks.size() == 28 and bad.is_empty(),
		"V3 28 条语音导入格式全为 16bit PCM：count=%d non_pcm=%s"
		% [peaks.size(), str(bad)])
	print("V3 len_min=%.3fs len_max=%.3fs len_total=%.1fs" % [min_len, max_len, total_len])
	# 抽查最长的一条：data.size() 应 ≈ 帧数×2（PCM16 mono），QOA 会是原文件的几十分之一
	var longest_key := ""
	var longest := 0.0
	for k in lens:
		if float(lens[k]) > longest:
			longest = float(lens[k])
			longest_key = String(k)
	if longest_key == "":
		_fail("V3", "peaks 为空，取不到最长语音")
		return
	var s := _load_stream(longest_key)
	if s == null:
		_fail("V3", "最长语音 %s 载不到" % longest_key)
		return
	var bytes := s.data.size()
	var expect := int(round(longest * float(s.mix_rate))) * 2 * (2 if s.stereo else 1)
	var ratio := float(bytes) / float(maxi(expect, 1))
	_ok(s.format == AudioStreamWAV.FORMAT_16_BITS and ratio > 0.9 and ratio < 1.1,
		"V3 最长一条 %s: format=%d mix=%dHz stereo=%s data=%dB 期望≈%dB 比值=%.3f（PCM16 应≈1.0）"
		% [longest_key, int(s.format), s.mix_rate, str(s.stereo), bytes, expect, ratio])


## 从 Aud 的缓存里拿 stream（voice_ready_check 只回摘要，不回对象）。
func _load_stream(key: String) -> AudioStreamWAV:
	var res = load("res://assets/audio/voice/%s.wav" % key)
	if res is AudioStreamWAV:
		return res
	return null


# ---- 附加信息（不计入 fails/warns）：私有 API 实跑一遍 -----------------------
func _wire_report(aud: Node) -> void:
	var before := String(aud.call("voice_ready_check").get("playing", ""))
	aud.call("play_voice", "a1_bang", 2)
	var during := String(aud.call("voice_ready_check").get("playing", ""))
	var player = aud.get("_voice_player")
	var playing := player != null
	aud.call("stop_voice")
	var after := String(aud.call("voice_ready_check").get("playing", ""))
	print("WIRE play_voice a1_bang_2: before=%s during=%s after_stop=%s player_created=%s"
		% [before, during, after, str(playing)])
	# 语音的 format（QOA=3 时 data 不是 PCM，峰值只能走常量表；见 audio.gd 的注）
	var peaks: Dictionary = aud.call("voice_ready_check").get("peaks", {})
	var fmts: Array = []
	for k in peaks:
		var fm := int((peaks[k] as Dictionary).get("fmt", -1))
		if not fmts.has(fm):
			fmts.append(fm)
	print("WIRE voice stream formats=%s (1=16bit PCM, 3=QOA)" % str(fmts))


# ---- 工具 -----------------------------------------------------------------

## 读 frames.json 的 hearsay（frame / who / scene / at / lines）。
func _read_zones() -> Array:
	var out: Array = []
	var f := FileAccess.open(FRAMES_PATH, FileAccess.READ)
	if f == null:
		return out
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return out
	for fr in (parsed as Dictionary).get("frames", []):
		var fid := String((fr as Dictionary).get("id", ""))
		for z in (fr as Dictionary).get("hearsay", []):
			var at: Array = (z as Dictionary).get("at", [0, 0])
			out.append({
				"frame": fid,
				"who": String((z as Dictionary).get("who", "")),
				"scene": String((z as Dictionary).get("scene", "")),
				"at": Vector2(float(at[0]), float(at[1])),
				"lines": (z as Dictionary).get("lines", []),
			})
	return out


func _pick_zone(zones: Array, frame_id: String, idx: int) -> Dictionary:
	var n := 0
	for z in zones:
		if String((z as Dictionary)["frame"]) != frame_id:
			continue
		if n == idx:
			return z
		n += 1
	return {}


func _read_scripts() -> Dictionary:
	var out := {}
	var d := DirAccess.open("res://scripts")
	if d == null:
		return out
	d.list_dir_begin()
	while true:
		var f := d.get_next()
		if f == "":
			break
		if f.ends_with(".gd"):
			out[f] = FileAccess.get_file_as_string("res://scripts/" + f)
	d.list_dir_end()
	return out


func _ok(cond: bool, msg: String) -> void:
	if cond:
		print("[PASS] " + msg)
	else:
		_fails += 1
		print("[FAIL] " + msg)


func _fail(tag: String, msg: String) -> void:
	_fails += 1
	print("[FAIL] %s %s" % [tag, msg])


func _warn(msg: String) -> void:
	_warns += 1
	print("[WARN] " + msg)


func _finish() -> void:
	print("AUDIO_WIRE_CHECK_DONE fails=%d warns=%d" % [_fails, _warns])
	quit(0)