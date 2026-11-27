extends Node

## 音频单例（autoload 名 = **Aud**，不是 Audio —— 避开 AudioServer/AudioStream 的自动补全撞名）。
##
## 设计口径（任务书 L18 §4）：
##   · 13 个 WAV 一次性 load 进内存（合计约 1.0MB，Web 导出反而更快；不流式、不读 user://）。
##   · 总线在 _ready() 里**运行时建**（AudioServer.add_bus），不碰 default_bus_layout.tres。
##   · SFX 用 8 个 AudioStreamPlayer 循环复用，同名可重叠（不打断上一条）。
##   · 循环环境音在加载时打上 LOOP_FORWARD；接缝由 tools/gen_audio.py 的 50ms 交叉淡化保证，
##     这里只负责「循环起来」，不做任何实时淡入淡出。
##   · 路径写错不静默：ready_check()["missing"] 会把加载失败的 key 报出来，_ready 时打一行日志。
##
## A1（2026-11-27）起本文件**已经接线**：`play()` 由 main.gd 在 8 个动作点调用，
## 语音走本文件新增的 `play_voice()` / `stop_voice()`（旁听字幕逐行喂进来）。
## 语音与音效不共用播放器：一句配音 3~6 秒，塞进 8 个 SFX 池会把脚步音挤掉。

const BUS_MASTER := "Master"
const BUS_AMBIENT := "Ambient"
const BUS_SFX := "SFX"
const BUS_VOICE := "Voice"

## SFX 表（任务书 §3 表 6–13）。key 就是游戏里调用时写的名字。
const SFX_PATHS := {
	"step_1": "res://assets/audio/step_1.wav",
	"step_2": "res://assets/audio/step_2.wav",
	# F5（2026-11-27）：脚步按地面材质分三档，素材由 lab/_mk_steps.py 从零合成
	# （22050Hz / 单声道 / 16bit / 60~120ms / 峰值 0.6 / 首尾 3ms 淡入淡出）。
	# step_1 / step_2 仍留在表里（老存档、老探针、别的调用点不用改），只是行走不再用它们。
	"step_grass": "res://assets/audio/steps/step_grass.wav",
	"step_path": "res://assets/audio/steps/step_path.wav",
	"step_field": "res://assets/audio/steps/step_field.wav",
	"shift_fwd": "res://assets/audio/shift_fwd.wav",
	"shift_back": "res://assets/audio/shift_back.wav",
	"axis": "res://assets/audio/axis.wav",
	"collect": "res://assets/audio/collect.wav",
	"ui_toggle": "res://assets/audio/ui_toggle.wav",
	"ending": "res://assets/audio/ending.wav",
}

## 环境底噪表（任务书 §3 表 1–5）。key 是**帧 id**（timeline.gd 用的那套）。
const AMBIENT_PATHS := {
	"a1_1926": "res://assets/audio/amb_a1.wav",
	"a2_1951": "res://assets/audio/amb_a2.wav",
	"a3_1976": "res://assets/audio/amb_a3.wav",
	"a4_2001": "res://assets/audio/amb_a4.wav",
	"a5_2026": "res://assets/audio/amb_a5.wav",
}

const POOL_SIZE := 8
const AMBIENT_DB := -6.0    # 底噪压在 SFX 之下（赛前不做音量设置，先给个能听的静态值）
const SFX_DB := -2.0

## —— A1 · 语音（旁听字幕逐行配音）——
## 文件名就是场景 id：`assets/audio/voice/<场景>_<行号>.wav`，7 场景 × 4 行 = 28 条。
## H2（2026-11-27）：这 28 条的 `.import` 从 `compress/mode=2`（QOA，有损）改成 `0`（PCM 无损），
## 因为用户听出「明显的 AI 嘟嘟声」，而 QOA 在语音这种信号上最容易出金属味/预回声。
## 现在 load() 回来 format=1（16bit PCM），峰值走 `_voice_peak()` 的实算分支。
const VOICE_ROOT := "res://assets/audio/voice/"
const VOICE_SCENES := ["a1_bang", "a2_well", "a2_field", "a3_field", "a4_site", "a4_field", "a5_road"]
const VOICE_LINES := 4
const VOICE_DB := 0.0
## 峰值归一化目标（任务书 §2.1）：28 条实测峰值 0.178–1.000，差 15dB；
## 不归一化的话同一场对话第一句吓人、第四句像蚊子。归一化到 0.85 留 1.5dB 余量给混音。
const VOICE_TARGET_PEAK := 0.85

## 28 条语音的峰值实测表（A1 改前 dump；单位 = 满刻度 1.0）。
## 这张表原本是**唯一**的峰值来源：那时 .import 是 `compress/mode=2`（QOA），
## `load()` 回来的 AudioStreamWAV 是 format=3，`data` 是**压缩后的字节**，不是 16bit PCM，
## 对压缩字节求峰值得到的是垃圾值。生成方式见 `lab/_a1_peaks2.py`（直接解源 WAV 的 PCM）。
## H2 起 .import 已是 `compress/mode=0`（PCM），`_voice_peak()` 会走实算分支，
## 这张表退化成「实算不可用时的兜底」，数值与实算同源、可以互相印证。
const VOICE_PEAKS := {
	"a1_bang_0": 0.732910, "a1_bang_1": 0.318726,
	"a1_bang_2": 0.756744, "a1_bang_3": 0.686951,
	"a2_well_0": 0.177887, "a2_well_1": 0.188354,
	"a2_well_2": 0.177856, "a2_well_3": 0.634338,
	"a2_field_0": 0.705688, "a2_field_1": 0.706299,
	"a2_field_2": 0.591736, "a2_field_3": 0.177856,
	"a3_field_0": 0.177856, "a3_field_1": 0.177856,
	"a3_field_2": 0.240936, "a3_field_3": 0.223358,
	"a4_site_0": 0.177856, "a4_site_1": 0.999969,
	"a4_site_2": 0.183075, "a4_site_3": 0.735382,
	"a4_field_0": 0.740326, "a4_field_1": 0.213165,
	"a4_field_2": 0.444061, "a4_field_3": 0.870178,
	"a5_road_0": 0.999969, "a5_road_1": 0.302734,
	"a5_road_2": 0.177856, "a5_road_3": 0.177887,
}

var _sfx: Dictionary = {}            # name -> AudioStreamWAV
var _amb: Dictionary = {}            # frame_id -> AudioStreamWAV
var _missing: Array = []             # 加载失败的 key（ready_check 里报出来）
var _pool: Array = []                # 8 个复用的 AudioStreamPlayer
var _pool_i := 0
var _amb_player: AudioStreamPlayer = null
var _current_ambient := ""

## —— A1 · 语音状态 ——
var _voices: Dictionary = {}         # "<场景>_<行号>" -> AudioStreamWAV（懒加载，播到才 load）
var _voice_peaks: Dictionary = {}    # key -> 实测峰值（缓存 _voice_peak() 的结果）
var _voice_missing: Array = []       # 加载失败的语音 key
var _voice_player: AudioStreamPlayer = null
var _voice_key := ""                 # 当前在播的语音 key（"" = 没在播）
## 这一句的「应该播完」时刻（Time.get_ticks_msec 口径；0 = 没有生效中的语音）。
## 它不是播放状态本身，是 `is_voice_playing()` 的**兜底**：某些音频驱动
## （尤其 headless 的 dummy 驱动 / 掉驱动的机器）`playing` 不够可靠，
## 靠流长度算出来的截止时刻能保证「问的人不会被永远钉在 true 上」。
var _voice_deadline_ms := 0


func _ready() -> void:
	# 收束黑幕会把整棵树暂停（ending_outro._pause_tree）。音频单例必须照常出声，
	# 否则「落定出口那一下的收束音」会被自己暂停掉。
	process_mode = Node.PROCESS_MODE_ALWAYS
	_ensure_buses()
	_sfx = _load_table(SFX_PATHS, false)
	_amb = _load_table(AMBIENT_PATHS, true)

	_amb_player = AudioStreamPlayer.new()
	_amb_player.name = "AmbientPlayer"
	_amb_player.bus = BUS_AMBIENT
	add_child(_amb_player)

	for i in POOL_SIZE:
		var p := AudioStreamPlayer.new()
		p.name = "Sfx%d" % i
		p.bus = BUS_SFX
		add_child(p)
		_pool.append(p)

	set_volume_db(BUS_AMBIENT, AMBIENT_DB)
	set_volume_db(BUS_SFX, SFX_DB)

	var rc := ready_check()
	print("AUDIO_READY streams=%d buses=%s ambient=%s missing=%s"
		% [rc["streams"], ",".join(rc["buses"]), rc["ambient"], ",".join(rc["missing"])])


# ---- 对外接口（任务书 §4，签名照抄，不自创） --------------------------------

## 播一条 SFX。同名可重叠，不打断上一条。
## `pitch` 只给「同一材质内的两个变体」用（脚步 ±1.5% 音高交替，见 main.gd 的 _tick_footstep）：
## 池播放器是复用的，所以**每次都必须显式写回**（默认 1.0），否则上一条的变调会留在下一发上。
func play(sfx: String, pitch: float = 1.0) -> void:
	if not _sfx.has(sfx):
		push_warning("Aud.play: 未登记的 SFX「%s」（见 SFX_PATHS）" % sfx)
		return
	if _pool.is_empty():
		return
	var p: AudioStreamPlayer = _pool[_pool_i]
	_pool_i = (_pool_i + 1) % _pool.size()
	p.stream = _sfx[sfx]
	p.pitch_scale = pitch if pitch > 0.0 else 1.0
	p.play()


# ---- F5 · 脚步材质（站位坐标 → 该响哪一档） --------------------------------

## 材质名 → SFX key。判不出材质（山坡 / 环岛内岛 / 房前空地 / 河坝）一律当草地。
const STEP_MATERIALS := {
	"grass": "step_grass",
	"path": "step_path",
	"field": "step_field",
}


## 站位坐标 → 材质名（"grass" / "path" / "field"）。
## 口径必须和 world_view.gd 的**画法**一致，否则会出现「看着是路、听着是草」：
##   · 路 = 带 `road:true` 的 rect，或 label=="路" 的 rect / polygon
##          （A1–A3 是 218 个 32px 路块 rect；A4/A5 主干道是 rect，环道/竖车道是 polygon）
##   · 田 = 无 label、非 road、solid=false 的 rect（world_view.gd 正是按这个条件贴田瓦片）
##   · 其余 = 草地（含 A4/A5 环道内那个 label=="岛" 的多边形）
## 优先级：路 > 田 > 草。polygon 一律用**奇偶规则**（射线交叉数）——
## A4/A5 的环道是「外圈 + 内孔」共 68 点的多边形，只测 bbox 会把内岛判成路。
func footstep_material(shapes: Array, at: Vector2) -> String:
	for s in shapes:
		if _is_road_shape(s, at):
			return "path"
	for s in shapes:
		if _is_field_rect(s, at):
			return "field"
	return "grass"


## SFX key（"step_grass" …）。判类失败的脏坐标也能拿到一个能干活的 key。
func footstep_key(shapes: Array, at: Vector2) -> String:
	return String(STEP_MATERIALS.get(footstep_material(shapes, at), "step_grass"))


func _is_road_shape(sd: Dictionary, at: Vector2) -> bool:
	var stype := String(sd.get("type", ""))
	var label := String(sd.get("label", ""))
	if stype == "rect":
		if not bool(sd.get("road", false)) and label != "路":
			return false
		return _in_rect(at, sd.get("rect", []))
	if stype == "polygon":
		if label != "路":
			return false
		return _in_polygon(at, sd.get("points", []))
	return false


func _is_field_rect(sd: Dictionary, at: Vector2) -> bool:
	if String(sd.get("type", "")) != "rect":
		return false
	if bool(sd.get("solid", false)) or bool(sd.get("road", false)):
		return false
	if String(sd.get("label", "")) != "":
		return false
	return _in_rect(at, sd.get("rect", []))


func _in_rect(at: Vector2, r: Array) -> bool:
	if r.size() < 4:
		return false
	var x := float(r[0])
	var y := float(r[1])
	return at.x >= x and at.x < x + float(r[2]) and at.y >= y and at.y < y + float(r[3])


## 奇偶规则点包含：从 at 向右打射线，数跨越几条边。points = [[x, y], ...]（世界坐标）。
func _in_polygon(at: Vector2, points: Array) -> bool:
	var n := points.size()
	if n < 3:
		return false
	var inside := false
	var j := n - 1
	for i in n:
		var pi: Array = points[i]
		var pj: Array = points[j]
		var xi := float(pi[0])
		var yi := float(pi[1])
		var xj := float(pj[0])
		var yj := float(pj[1])
		if (yi > at.y) != (yj > at.y):
			var xc := xi + (at.y - yi) * (xj - xi) / (yj - yi)
			if at.x < xc:
				inside = not inside
		j = i
	return inside


## 切环境底噪（"a1_1926" … "a5_2026"）。同名重复调用是 no-op（不重启循环）。
func ambient(frame_id: String) -> void:
	if frame_id == _current_ambient:
		return
	if not _amb.has(frame_id):
		push_warning("Aud.ambient: 未登记的帧「%s」（见 AMBIENT_PATHS）" % frame_id)
		return
	_current_ambient = frame_id
	_amb_player.stream = _amb[frame_id]
	_amb_player.play()


func stop_ambient() -> void:
	_current_ambient = ""
	if _amb_player != null:
		_amb_player.stop()
		_amb_player.stream = null


## 播一句旁听配音（scene 就是帧表里 zone 的 `"scene"`，line = 0..3）。
## 同一时刻只有一路语音：新的直接打断旧的（字幕现在是一条播完才出下一条）。
## 音量按 VOICE_TARGET_PEAK 归一化后再上总线 —— 不改 WAV、不动 .import。
func play_voice(scene: String, line: int) -> void:
	_ensure_voice()
	var s := _voice_stream(scene, line)
	if s == null:
		return
	var key := "%s_%d" % [scene, line]
	_voice_key = key
	_voice_player.stream = s
	_voice_player.volume_db = VOICE_DB + linear_to_db(_voice_gain(key, s))
	_voice_player.play()
	# 兜底截止时刻：流长 + 0.25s 容差。`_voice_player.playing` 不可靠时它保底。
	_voice_deadline_ms = Time.get_ticks_msec() + int(ceil(s.get_length() * 1000.0)) + 250


## 停掉正在播的语音（走出半径 / 切轴 / 世界停 / 再按 E 都走这里）。
func stop_voice() -> void:
	_voice_key = ""
	_voice_deadline_ms = 0
	if _voice_player != null:
		_voice_player.stop()
		_voice_player.stream = null


## H2 · 这一句配音还在响吗？旁听字幕每帧问一次，决定「要不要出下一行」。
## 三个 false 出口都要能立刻返回，绝不能把字幕卡死（任务书 §2.2）：
##   · 没有播放器 / 没在播 / 已被 stop_voice 掐断；
##   · 超过「流长 + 容差」的兜底截止时刻（驱动不报状态时也不会永远 true）；
##   · 播放器自己报 playing=false（自然播完或被外部停掉）。
func is_voice_playing() -> bool:
	if _voice_player == null or _voice_key == "":
		return false
	if _voice_deadline_ms <= 0 or Time.get_ticks_msec() >= _voice_deadline_ms:
		return false
	return _voice_player.playing


## 给断言/调试用：语音的加载与归一化情况。
## {"loaded": 28, "missing": [], "peaks": {key: {peak, gain, norm, db, fmt}}, "db", "target", "bus"}
func voice_ready_check() -> Dictionary:
	_ensure_voice()
	var loaded := 0
	var peaks := {}
	for scene in VOICE_SCENES:
		for line in VOICE_LINES:
			var key := "%s_%d" % [scene, line]
			var s := _voice_stream(scene, line)
			if s == null:
				continue
			loaded += 1
			var peak := _voice_peak(key, s)
			var gain := VOICE_TARGET_PEAK / maxf(peak, 0.001)
			peaks[key] = {
				"peak": peak,
				"gain": gain,
				"norm": peak * gain,           # 归一化后的峰值（目标 0.85）
				"db": linear_to_db(gain),
				"fmt": int(s.format),          # H2 起应为 1 = 16bit PCM（改前是 3 = QOA）
				"len": s.get_length(),         # 秒数（V2 节奏/包体核算都用得上）
			}
	return {
		"loaded": loaded,
		"missing": _voice_missing.duplicate(),
		"peaks": peaks,
		"db": VOICE_DB,
		"target": VOICE_TARGET_PEAK,
		"bus": AudioServer.get_bus_index(BUS_VOICE),
		"playing": _voice_key,
	}


func set_volume_db(bus: String, db: float) -> void:
	var idx := AudioServer.get_bus_index(bus)
	if idx == -1:
		push_warning("Aud.set_volume_db: 没有总线「%s」" % bus)
		return
	AudioServer.set_bus_volume_db(idx, db)


## 给断言/调试用：streams 应该是 16（8 SFX + 5 环境底噪 + F5 三档脚步，F5 之前是 13），
## buses 应该是 [Master, Ambient, SFX]。
## ⚠️ 第一句语音播过之后会多一条 `Voice`（它按需建，见 _ensure_voice）；
##    _ready() 这一刻还是 3 条 —— 老门禁 _mdtest/audio_check.gd 断的就是这个数。
func ready_check() -> Dictionary:
	var buses: Array = []
	for i in AudioServer.get_bus_count():
		buses.append(AudioServer.get_bus_name(i))
	return {
		"streams": _sfx.size() + _amb.size(),
		"buses": buses,
		"ambient": _current_ambient,
		"missing": _missing.duplicate(),
	}


# ---- 内部 ------------------------------------------------------------------

func _ensure_buses() -> void:
	_bus_or_add(BUS_MASTER)    # Master 一定在，这里只是兜住「被别的东西清空」的情况
	_bus_or_add(BUS_AMBIENT)
	_bus_or_add(BUS_SFX)


func _bus_or_add(bus_name: String) -> int:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx != -1:
		return idx
	AudioServer.add_bus()
	idx = AudioServer.get_bus_count() - 1
	AudioServer.set_bus_name(idx, bus_name)
	AudioServer.set_bus_send(idx, BUS_MASTER)
	return idx


func _load_table(paths: Dictionary, looped: bool) -> Dictionary:
	var out := {}
	for key in paths:
		var path: String = paths[key]
		if not ResourceLoader.exists(path):
			push_error("Aud: 音频文件缺失「%s」→ %s" % [key, path])
			_missing.append(key)
			continue
		var s = load(path)
		if s == null or not (s is AudioStreamWAV):
			push_error("Aud: 不是 AudioStreamWAV「%s」→ %s" % [key, path])
			_missing.append(key)
			continue
		if looped:
			_apply_loop(s)
		out[key] = s
	return out


## 让 AudioStreamWAV 整段循环。16-bit 单声道 ⇒ 帧数 = data.size() / 2。
func _apply_loop(s: AudioStreamWAV) -> void:
	var frames := s.data.size() / 2
	if frames <= 0:
		return
	s.loop_mode = AudioStreamWAV.LOOP_FORWARD
	s.loop_begin = 0
	s.loop_end = frames


# ---- 内部 · 语音 -----------------------------------------------------------

## 语音总线与播放器**懒建**：一场游戏可能一句配音都不播（玩家直奔结局），
## 28 条 5.4MB 的语音也不该在启动时全塞进内存。
## 顺带保住一个既有约定：`ready_check()["buses"]` 在没播过语音时仍是 Master/Ambient/SFX 三条。
func _ensure_voice() -> void:
	if _voice_player != null:
		return
	_bus_or_add(BUS_VOICE)
	set_volume_db(BUS_VOICE, VOICE_DB)
	_voice_player = AudioStreamPlayer.new()
	_voice_player.name = "VoicePlayer"
	_voice_player.bus = BUS_VOICE
	# 收束期间整棵树暂停，语音/音效要能继续（和上面 _ready 的 process_mode 同一件事）。
	add_child(_voice_player)


func _voice_path(scene: String, line: int) -> String:
	return "%s%s_%d.wav" % [VOICE_ROOT, scene, line]


## 懒加载一条语音（加载失败报一次错 + 记进 _voice_missing，之后不再重试打日志）。
func _voice_stream(scene: String, line: int) -> AudioStreamWAV:
	if not VOICE_SCENES.has(scene) or line < 0 or line >= VOICE_LINES:
		push_warning("Aud.play_voice: 没有这条配音「%s_%d」" % [scene, line])
		return null
	var key := "%s_%d" % [scene, line]
	if _voices.has(key):
		return _voices[key]
	var path := _voice_path(scene, line)
	if not ResourceLoader.exists(path):
		push_error("Aud: 语音缺失「%s」→ %s" % [key, path])
		if not _voice_missing.has(key):
			_voice_missing.append(key)
		return null
	var s = load(path)
	if s == null or not (s is AudioStreamWAV):
		push_error("Aud: 不是 AudioStreamWAV「%s」→ %s" % [key, path])
		if not _voice_missing.has(key):
			_voice_missing.append(key)
		return null
	_voices[key] = s
	return s


## 峰值：16bit PCM 就实算（H2 起 .import 是 compress/mode=0，走的正是这一支），
## 否则用 VOICE_PEAKS 的实测表（老 QOA 产物 data 不是 PCM，实算没有意义）。
func _voice_peak(key: String, s: AudioStreamWAV) -> float:
	if _voice_peaks.has(key):
		return _voice_peaks[key]
	var peak := 0.0
	if int(s.format) == AudioStreamWAV.FORMAT_16_BITS and s.data.size() >= 2:
		var data: PackedByteArray = s.data
		var top := 0
		var n := data.size() / 2
		for i in n:
			var a := absi(data.decode_s16(i * 2))
			if a > top:
				top = a
		peak = float(top) / 32768.0
	else:
		peak = float(VOICE_PEAKS.get(key, 1.0))
	_voice_peaks[key] = peak
	return peak


func _voice_gain(key: String, s: AudioStreamWAV) -> float:
	# 0.001 兜住全零文件（除零会得到 INF，volume_db=+inf 会把总线炸掉）
	return VOICE_TARGET_PEAK / maxf(_voice_peak(key, s), 0.001)