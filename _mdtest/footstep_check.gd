extends SceneTree

## F5 · 脚步材质自检（S1 判类 / S2 素材 + 接线）。
## 跑法：godot --headless --path . -s res://_mdtest/footstep_check.gd
##
## 测什么：
##   S1 判类：草 / 路 / 田 各两个代表坐标，A1 与 A5 都覆盖；外加几个「会骗人」的边界点
##       （A5 环道内岛、路面下沿、主车道 polygon）。判类函数就住在 autoload「Aud」上
##       （scripts/audio.gd 的 footstep_material），这里用 root.get_node("Aud") 调，
##       和 main.gd 的调用路径完全一致。
##   S2 素材：三个新 WAV 都在 SFX_PATHS 里、能 load 成 AudioStreamWAV、
##       22050Hz / 16bit / 单声道 / 60~120ms / 峰值 0.6 / 首尾采样为 0，
##       且 AUDIO_READY 的 streams 由 13 变 16。
##
## 不测什么（写进反馈的「没做到」）：
##   · 「听起来三档确实不一样」只能人耳在真机上听 —— headless 的音频驱动是 dummy，
##     这里只做数值（时长 / 峰值 / 首尾），频谱质心差异在 lab/_mk_steps.py 里算。
##   · 「走路真的按材质挑素材」需要跑主场景喂输入，headless 下没有 Input 注入的老实办法；
##     这里改为验证 main.gd 调用的那个 entry（footstep_key）返回的 key 都在 SFX_PATHS 里。
##
## 为什么自己读 frames.json 而不走 timeline.gd：main.gd 传给判类函数的就是
## FrameData.shapes，而 scripts/frame_data.gd:21 写明「每项是 Dictionary，直接来自 frames.json」，
## 所以这里用同一份 JSON 解出来的 dict 就是运行时看到的对象，还少一层依赖。
##
## ⚠️ 老门禁 _mdtest/audio_check.gd 的 EXPECT_STREAMS 还是 13，加了三个 SFX 之后它会红
##    （那个文件不在本任务的改动清单里，只能在反馈里写一行改法：EXPECT_STREAMS := 16）。

const FRAMES_PATH := "res://data/frames.json"

## F5 之前 ready_check().streams = 13（8 SFX + 5 环境底噪）；+3 档脚步 = 16。
const STREAMS_BEFORE := 13
const STREAMS_AFTER := 16

const SR := 22050
const PEAK_TARGET := 0.6
const PEAK_TOL := 0.02
const MIN_MS := 60.0
const MAX_MS := 120.0
const EDGE_TOL := 1.0 / 32768.0     # 首尾采样「等于 0」的容差（就是 1 个 LSB）

## 三档新素材（路径必须和 scripts/audio.gd 的 SFX_PATHS 一致，下面会逐条比对）。
const STEP_WAVS := {
	"step_grass": "res://assets/audio/steps/step_grass.wav",
	"step_path": "res://assets/audio/steps/step_path.wav",
	"step_field": "res://assets/audio/steps/step_field.wav",
}

## S1 样例表。want = 期望材质名；why = 这个点为什么值得测。
## 坐标全部是**世界坐标**（和 tl.char_pos 同一口径），并且都落在可站立的空地上。
## 2026-11-28 v6 整体右移 10 格（ΔX=+320）：下表 x 已同步 +320，y 不变。
const CASES := [
	# —— 草地 ×2（A1 + A5）——
	{"frame": "a1_1926", "at": Vector2(2368, 1200), "want": "grass", "why": "A1 中部空地"},
	{"frame": "a5_2026", "at": Vector2(2368, 1664), "want": "grass", "why": "A5 环道内岛中心"},
	# —— 路 ×2（A1 + A5）——
	{"frame": "a1_1926", "at": Vector2(2384, 1504), "want": "path", "why": "A1 主干道（road:true 的 rect）"},
	{"frame": "a5_2026", "at": Vector2(2368, 900), "want": "path", "why": "A5 竖车道（label=路 的 polygon）"},
	# —— 田 ×2（A5 没有田，两个都在 A1；见反馈的已知缺口）——
	{"frame": "a1_1926", "at": Vector2(620, 2700), "want": "field", "why": "A1 南边大片田"},
	{"frame": "a1_1926", "at": Vector2(4032, 416), "want": "field", "why": "A1 东北田块（无 label、solid=false 的 rect）"},
	# —— 会骗人的边界点（判类写错就会在这里红）——
	{"frame": "a5_2026", "at": Vector2(2420, 1690), "want": "grass", "why": "内岛边上：只测 bbox 会把环道内岛判成路"},
	{"frame": "a5_2026", "at": Vector2(2400, 1560), "want": "grass", "why": "内岛偏北（离环道只隔 70px）"},
	{"frame": "a5_2026", "at": Vector2(1320, 1664), "want": "path", "why": "A5 西侧主路（road:true 的 rect）"},
	{"frame": "a5_2026", "at": Vector2(2368, 1864), "want": "path", "why": "start_pos 本身落在环道上（开局第一声就是石板）"},
]

var fails := 0
var _shapes := {}      # frame_id -> Array（每项是 frames.json 里的 shape dict）


func _ok(cond: bool, label: String, detail: String = "") -> void:
	if cond:
		print("PASS %s%s" % [label, "" if detail == "" else "  [%s]" % detail])
	else:
		print("FAIL %s  [%s]" % [label, detail])
		fails += 1


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	await process_frame     # 等 autoload「Aud」的 _ready 跑完（它要 load 资源、打 AUDIO_READY）
	await process_frame

	_load_frames()
	_classify_checks()
	_asset_checks()

	print("---- S1 判类样例表 ----")
	for c in CASES:
		print("  %-8s (%.0f,%.0f) → %-5s  %s"
			% [c["frame"], (c["at"] as Vector2).x, (c["at"] as Vector2).y, c["want"], c["why"]])

	print("FOOTSTEP_CHECK_DONE fails=%d" % fails)
	if fails == 0:
		print("FOOTSTEP_OK 判类(草/路/田 + 环道内岛) / 三个 WAV 22050Hz·16bit·mono·60~120ms·峰值0.6 / streams %d→%d"
			% [STREAMS_BEFORE, STREAMS_AFTER])
	else:
		print("FOOTSTEP_FAIL 见上面的 FAIL 行")
	quit(1 if fails > 0 else 0)


# ---- 数据 -----------------------------------------------------------------

func _load_frames() -> void:
	var f := FileAccess.open(FRAMES_PATH, FileAccess.READ)
	if f == null:
		_ok(false, "S1 读得到 data/frames.json", FRAMES_PATH)
		return
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if not (parsed is Dictionary):
		_ok(false, "S1 frames.json 能解析成 Dictionary", "")
		return
	for fd in (parsed as Dictionary).get("frames", []):
		_shapes[String(fd.get("id", ""))] = fd.get("shapes", [])
	_ok(_shapes.size() == 5, "S1 frames.json 里 5 帧都在", "ids=%s" % ",".join(_shapes.keys()))


# ---- S1 判类 ---------------------------------------------------------------

func _classify_checks() -> void:
	var aud = root.get_node_or_null("Aud")
	_ok(aud != null, "S1 autoload「Aud」已挂到 /root", "node=%s" % str(aud))
	if aud == null:
		return

	# 判类函数必须真的在 Aud 上（main.gd 就是这么调的；放错文件 = 运行期才炸）
	_ok(aud.has_method("footstep_material"), "S1 Aud.footstep_material() 存在", "")
	_ok(aud.has_method("footstep_key"), "S1 Aud.footstep_key() 存在", "")
	if not aud.has_method("footstep_material"):
		return

	for c in CASES:
		var fid := String(c["frame"])
		var at: Vector2 = c["at"]
		var want := String(c["want"])
		var shapes: Array = _shapes.get(fid, [])
		_ok(not shapes.is_empty(), "S1 帧 %s 有 shapes" % fid, "%d 个" % shapes.size())
		if shapes.is_empty():
			continue
		var got := String(aud.footstep_material(shapes, at))
		_ok(got == want, "S1 %s (%.0f,%.0f) 判成 %s" % [fid, at.x, at.y, want],
			"got=%s  %s" % [got, c["why"]])
		# key 必须等于 STEP_MATERIALS 里的那张映射（漏改映射表 = 静音）
		var key := String(aud.footstep_key(shapes, at))
		_ok(key == "step_" + want, "S1 %s 对应的 SFX key == step_%s" % [fid, want], "got=%s" % key)

	# 反面证据：这三档不是「全都返回同一个值」——样例表本身必须覆盖三种结果
	var kinds := {}
	for c in CASES:
		kinds[String(c["want"])] = true
	_ok(kinds.size() == 3, "S1 样例覆盖草/路/田三种结果", "kinds=%s" % ",".join(kinds.keys()))

	# 数据口径提醒：frames.json 里没有 label=="田" 的 shape，田就是「无 label、非 road、
	# solid=false 的 rect」（world_view.gd 也照这个条件贴田瓦片）。哪天数据改了要回来看这里。
	var field_labeled := 0
	for fid in _shapes:
		for s in _shapes[fid]:
			if String(s.get("label", "")).contains("田"):
				field_labeled += 1
	print("INFO label 含「田」的 shape 数 = %d（0 = 田仍然只有「无 label 的 rect」这一种写法）"
		% field_labeled)


# ---- S2 素材 ---------------------------------------------------------------

func _asset_checks() -> void:
	var aud = root.get_node_or_null("Aud")
	if aud == null:
		return

	var rc: Dictionary = aud.ready_check()
	_ok(int(rc["streams"]) == STREAMS_AFTER,
		"S2 ready_check().streams == %d（F5 之前是 %d）" % [STREAMS_AFTER, STREAMS_BEFORE],
		"streams=%d" % int(rc["streams"]))
	_ok((rc["missing"] as Array).is_empty(), "S2 没有加载失败的 key",
		",".join(rc["missing"]))

	var table: Dictionary = aud.get_script().get_script_constant_map()["SFX_PATHS"]
	for key in STEP_WAVS:
		var path := String(STEP_WAVS[key])
		_ok(table.has(key), "S2 SFX_PATHS 里有 %s" % key, "keys=%d" % table.size())
		if not table.has(key):
			continue
		_ok(String(table[key]) == path, "S2 %s 的路径对得上" % key, String(table[key]))
		_ok(ResourceLoader.exists(path), "S2 %s 资源存在" % key, path)

		var st = load(path)
		_ok(st is AudioStreamWAV, "S2 %s load 成 AudioStreamWAV" % key, type_string(typeof(st)))
		if not (st is AudioStreamWAV):
			continue
		var w: AudioStreamWAV = st
		_ok(w.mix_rate == SR, "S2 %s 采样率 == %d" % [key, SR], "%d" % w.mix_rate)
		_ok(not w.stereo, "S2 %s 单声道" % key, "stereo=%s" % str(w.stereo))
		_ok(w.format == AudioStreamWAV.FORMAT_16_BITS, "S2 %s 16bit PCM" % key,
			"format=%d" % w.format)

		var frames := w.data.size() / 2
		var ms := float(frames) * 1000.0 / float(SR)
		_ok(ms >= MIN_MS and ms <= MAX_MS, "S2 %s 时长 %.1fms 落在 %.0f~%.0fms"
			% [key, ms, MIN_MS, MAX_MS], "frames=%d" % frames)

		var peak := 0.0
		for i in frames:
			var a := absf(float(w.data.decode_s16(i * 2)) / 32768.0)
			if a > peak:
				peak = a
		_ok(absf(peak - PEAK_TARGET) <= PEAK_TOL,
			"S2 %s 峰值 %.3f ≈ %.2f" % [key, peak, PEAK_TARGET],
			"rms 不算，只核峰值")

		var head := absf(float(w.data.decode_s16(0)) / 32768.0)
		var tail := absf(float(w.data.decode_s16((frames - 1) * 2)) / 32768.0)
		_ok(head <= EDGE_TOL and tail <= EDGE_TOL, "S2 %s 首尾采样为 0（3ms 淡入淡出）"
			% key, "head=%.6f tail=%.6f" % [head, tail])

	# 老素材不能消失：别的调用点（老探针 / 老存档）还在用 step_1 / step_2
	_ok(table.has("step_1") and table.has("step_2"), "S2 老的 step_1 / step_2 仍留在表里",
		"兼容不改调用方")

	# play(key, pitch)：池播放器是复用的，pitch 必须每次都写回，否则上一发的变调会粘住
	aud.play("step_path", 0.985)
	var pitched := -1.0
	for c in aud.get_children():
		if c is AudioStreamPlayer and c.stream != null:
			pitched = (c as AudioStreamPlayer).pitch_scale
	_ok(absf(pitched - 0.985) < 0.001, "S2 play(key, 0.985) 把变调写进池播放器",
		"pitch_scale=%.3f" % pitched)
	aud.play("step_grass")
	var reset := -1.0
	for c in aud.get_children():
		if c is AudioStreamPlayer and c.stream != null:
			reset = (c as AudioStreamPlayer).pitch_scale
	_ok(absf(reset - 1.0) < 0.001, "S2 下一次 play(key) 把变调写回 1.0（不粘上一发）",
		"pitch_scale=%.3f" % reset)