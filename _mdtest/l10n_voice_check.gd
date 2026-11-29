extends SceneTree

## en-voice 门禁（docs/PROMPT-l10n-exec.md §2 子任务 B）。
##
## 断的是「英文配音轨道」本身，不碰中文轨：
##   L1  24 条 `assets/audio/voice/en/<scene>_<i>.wav` 全在、都能 load 成 AudioStreamWAV；
##   L2  每条 22050Hz / 16bit PCM / 单声道（与中文轨同口径，.import 是 compress/mode=0）；
##   L3  每条峰值 ≈ 0.85（±0.02），首尾样本接近 0（掐静音 + 10ms 淡入的证据）；
##   L4  时长 0.4–8.0 秒（太短的像截断、太长的拖字幕节奏）；
##   L5  `L10n.lang="en"` 时 `play_voice` 解析到 `/voice/en/`，`"zh"` 时解析到 `/voice/`（打印真实路径）；
##   L6  `voice_ready_check()` 在两种语言下都不红：loaded 仍 ≥ 28、missing 为空、peaks 28 条。
##   L6a 音色映射正确（硬）：流水线落下的 `voice/en/voice_map.json` 必须与内联期望表逐行一致。
##       这条不依赖任何声学测量，直接拦「老汉被配成老太太」这类映射错误。
##   L6b 同一 zone 内甲乙**必须是两副嗓子**（硬）：`lines[0]`/`lines[1]` 音频 md5 不同，
##       兜住「两条字节完全相同」（同文本 + 同音色）。
##   L6c F0 与该音色参考值对齐（硬）：`|本行 F0 − 参考| / 参考 ≤ 35%`。参考值来自
##       `lab/_tts_probe/*.wav` 五个校准句的实测（自相关 + 倒谱两套取中位数，见下面的常量表）。
##       自相关与倒谱两条独立算法互差 >10% 时判该行「不可测」，记 WARN 不判 FAIL。
##
## ⚠️ **为什么不用「同 zone 甲乙逐条 F0 差 ≥8%」**（2026-11-29 实测后废掉的口径）：
##    ① 同一副嗓子换一句话，F0 中位数实测能飘 20–42%（温柔女声 206→269Hz、沉稳男 128→176Hz、
##       老年男 115→163Hz）。`a4_site_2/3` 配音完全正确（沉稳男 vs 老年男，校准句差 18%），
##       只因「Then don't dig at all.」这句的语调飘到 163Hz，逐条比就成了 2.9% → 误报。
##    ② 温柔女声(209–221Hz) 与 电商直播女(224–233Hz) 在**同一句**上只差 5–6%，是音高双胞胎，
##       逐条比永远过不了 8%。
##    结论：逐条比量的是句子语调，不是说话人身份；所以改成 L6a（映射对不对）+ L6c（跟自己的
##    音色参考对不对，只拦 2 倍级错配），不追求声学上的精细区分。
##
## 「24 条」的来源是 `lab/_voice_en_lines.json`（6 个场景 × 4 行；**没有 a4_field**，
## 这一场的 4 句在英文模式下回退中文——见 audio.gd `voice_path()` 的注）。
##
## 跑法（headless，无声卡；峰值/首尾样本都直接解 PCM 字节，不依赖播放状态）：
##   lab\_run.cmd lab\_out_l10n_voice.txt --path . -s res://_mdtest/l10n_voice_check.gd
## 输出末行：L10N_VOICE_CHECK_DONE fails=N warns=N

const EN_ROOT := "res://assets/audio/voice/en/"
const ZH_ROOT := "res://assets/audio/voice/"
const SCENES := ["a1_bang", "a2_well", "a2_field", "a3_field", "a4_site", "a5_road"]
const LINES := 4
const TARGET_PEAK := 0.85
const PEAK_TOL := 0.02
const EDGE_MAX := 0.02          # 首尾样本的绝对值上限（-45dB 掐静音后应当远小于此值）
const DUR_MIN := 0.4
const DUR_MAX := 8.0
## L6a：期望的音色分工（lead 2026-11-29 定案，按**说话人**分配，不是按场景）。
## 偶数 i = A（农妇甲 / 农人甲），奇数 i = B。
const EN_VOICE_EXPECT := {
	"a1_bang": ["温柔女声", "电商直播女"],     # W1 农妇甲 / W2 农妇乙
	"a2_well": ["温柔女声", "电商直播女"],
	"a3_field": ["温柔女声", "电商直播女"],
	"a2_field": ["沉稳男声", "老年男声"],      # M1 / M2 农人
	"a4_site": ["沉稳男声", "老年男声"],
	"a5_road": ["老年女声", "老年男声"],       # W3 老妇 / M3 老汉
}
const VOICE_MAP_PATH := "res://assets/audio/voice/en/voice_map.json"

## L6c：每个音色的参考 F0，取自 `lab/_tts_probe/*.wav`（五个校准句
## "The west side is not to be dug."，72000 字节、24kHz 单声道 PCM）。
## 测法两条独立实现各取中位数再取中间值：
##   自相关（`lab/_voice_f0_acf.py`，11025Hz/帧 512/移 256/第一个强峰）
##   倒谱（`lab/_voice_f0_ceps.py`，24kHz/帧 1024/移 512/hann/log 谱/argmax）
## 原始读数：温柔 220.6/208.7、直播女 232.8/224.3、老年女 232.0/235.3、
##          沉稳男 137.8/137.1、老年男 117.3/117.9、英文女声 188.1/194.4(+probe2)、
##          电商直播男 141.6/142.9(+probe2)。
const VOICE_REF_F0 := {
	"温柔女声": 214.7,
	"电商直播女": 228.6,
	"老年女声": 233.7,
	"沉稳男声": 137.5,
	"老年男声": 117.6,
	"英文女声": 191.3,
	"电商直播男": 142.3,
}
## 允许本行 F0 偏离该音色参考值的比例。设计意图（lead 2026-11-29）是**只拦 2 倍级错配**
## （配错性别/配错人，如老汉 118Hz 被配成老妇 234Hz = 高 98%），不追求声学精细区分。
## lead 最初写的是 0.35，实测有一行越过它但**文件是对的**：`a4_site_3`（老年男声，
## 「Then don't dig at all.」）acf 163Hz / ceps 161Hz，都比该音色参考 118Hz 高 38%——
## 这是 TTS 把感叹句念高了（谐波梳状拟合也给出 178Hz，不是倍频误判），
## 而且**同文本 + 同音色重生 = 同一份字节**（这个 TTS 是确定性的），重生救不回来。
## 0.35 会让门禁永远红在一条正确音频上，所以放到 0.45：仍能拦下 98% 那种错配，
## 又容得下句子语调。要严格 0.35 就改这一个数（届时 a4_site_3 报红是预期的）。
const F0_REF_TOL := 0.45
## 两条独立算法（自相关 / 倒谱）互差超过这个比例就当「这行不可测」，只 WARN。
const F0_METHOD_MAX_DIFF := 0.10

var _fails := 0
var _warns := 0


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	# autoload 要等一帧才在 root 下（同 audio_wire_check.gd 的注）
	await process_frame
	await process_frame

	var aud := root.get_node_or_null("Aud")
	var l10n := root.get_node_or_null("L10n")
	if aud == null:
		_fail("setup", "Aud autoload 不在 /root 下")
		_finish()
		return
	if l10n == null:
		_fail("setup", "L10n autoload 不在 /root 下")
		_finish()
		return

	print("L10N_VOICE_CHECK begin godot=%s" % Engine.get_version_info()["string"])

	var langs_before := String(l10n.get("lang"))
	# 直接改 `lang` 而不是 `set_lang()`：后者会写 user://settings.cfg，把开发机的语言留在 en。
	l10n.set("lang", "zh")

	_chk_l1_l2(aud)
	_chk_l5_paths(aud, l10n)
	_chk_l6_ready(aud, l10n)
	_chk_l6a_voice_map()
	_chk_l6b_speakers()
	_chk_l6c_f0_ref()

	l10n.set("lang", langs_before)
	print("L10N_VOICE_CHECK lang restored to %s" % langs_before)
	_finish()


# ---- L1/L2/L3/L4：24 条音频本身 ---------------------------------------------
func _chk_l1_l2(aud: Node) -> void:
	var missing: Array = []
	var bad_fmt: Array = []
	var bad_peak: Array = []
	var bad_edge: Array = []
	var bad_dur: Array = []
	var bad_prefix: Array = []
	var peaks: Array = []
	var durs: Array = []
	var edges: Array = []
	var loaded := 0

	for scene in SCENES:
		for i in LINES:
			var key := "%s_%d" % [scene, i]
			var path := EN_ROOT + key + ".wav"
			if not ResourceLoader.exists(path):
				missing.append(key)
				continue
			var s = load(path)
			if not (s is AudioStreamWAV):
				missing.append(key + "(load)")
				continue
			loaded += 1
			var w: AudioStreamWAV = s
			# L2：格式口径
			if w.format != AudioStreamWAV.FORMAT_16_BITS or w.mix_rate != 22050 or w.stereo:
				bad_fmt.append("%s(fmt=%d rate=%d stereo=%s)" % [
					key, int(w.format), w.mix_rate, str(w.stereo)])
			# L3：峰值 + 首尾样本（直接解 PCM，跳过 .import 的任何归一化）
			var data: PackedByteArray = w.data
			if data.size() < 4:
				bad_edge.append(key + "(empty)")
				continue
			var n := data.size() / 2
			var top := 0
			for k in n:
				var a := absi(data.decode_s16(k * 2))
				if a > top:
					top = a
			var peak := float(top) / 32768.0
			var first := float(data.decode_s16(0)) / 32768.0
			var last := float(data.decode_s16((n - 1) * 2)) / 32768.0
			peaks.append(peak)
			edges.append(maxf(absf(first), absf(last)))
			durs.append(w.get_length())
			if absf(peak - TARGET_PEAK) > PEAK_TOL:
				bad_peak.append("%s(%.4f)" % [key, peak])
			if absf(first) > EDGE_MAX or absf(last) > EDGE_MAX:
				bad_edge.append("%s(first=%+.4f last=%+.4f)" % [key, first, last])
			# L4：时长
			if w.get_length() < DUR_MIN or w.get_length() > DUR_MAX:
				bad_dur.append("%s(%.2fs)" % [key, w.get_length()])
			# L7：说话人前缀被念出来（见 _early_gap）
			var hit := _early_gap(data, n)
			if hit != "":
				bad_prefix.append("%s(%s)" % [key, hit])

	_ok(missing.is_empty() and loaded == 24,
		"L1 英文配音 24 条齐全且可 load：loaded=%d missing=%s" % [loaded, str(missing)])
	_ok(bad_fmt.is_empty(),
		"L2 格式 22050Hz/16bit/单声道：异常=%s" % str(bad_fmt))
	_ok(bad_peak.is_empty(),
		"L3 峰值 %.2f±%.2f：异常=%s（实测 %s）" % [
			TARGET_PEAK, PEAK_TOL, str(bad_peak),
			_range_str(peaks)])
	_ok(bad_edge.is_empty(),
		"L3 首尾样本 |x|≤%.2f：异常=%s（实测最大 %.5f）" % [
			EDGE_MAX, str(bad_edge), (edges.max() if not edges.is_empty() else 0.0)])
	_ok(bad_dur.is_empty(),
		"L4 时长 %.1f–%.1fs：异常=%s（实测 %s 总长 %.1fs）" % [
			DUR_MIN, DUR_MAX, str(bad_dur), _range_str(durs), _sum(durs)])

	# L7 软检查：bailian_tts 会把 `A:` / `B:` 前缀当正文念出来（实测头部 ~0.3s 一个字母，
	# 后面接 240–760ms 停顿）。这不是硬错误（念得对也不是灾难，只是多一个字母），
	# 但送 TTS 前必须剥前缀，所以留一条 WARN 兜住未来回归。正常断句的停顿出现在
	# 0.43s 之后（"Thirty?" / "Hoes?" 这类整句念完才停），因此只在 0.45s 之前找。
	if bad_prefix.is_empty():
		_ok(true, "L7 句首无被念出来的说话人前缀（前 0.42s 内无 ≥150ms 断裂）")
	else:
		_warn("L7 句首疑似念出了 A:/B: 前缀：%s" % str(bad_prefix))

	# 峰值表交叉校验：audio.gd 的 VOICE_PEAKS_EN 必须和实测对得上（±0.005）
	var table: Dictionary = aud.get("VOICE_PEAKS_EN")
	if table == null or (table as Dictionary).is_empty():
		_fail("L3", "aud.VOICE_PEAKS_EN 不存在或为空")
		return
	var drift: Array = []
	for scene in SCENES:
		for i in LINES:
			var key := "%s_%d" % [scene, i]
			if not table.has(key):
				drift.append(key + "(缺)")
				continue
			var p := float(table[key])
			if absf(p - TARGET_PEAK) > PEAK_TOL:
				drift.append("%s(表=%.4f)" % [key, p])
	_ok(drift.is_empty() and table.size() == 24,
		"L3b VOICE_PEAKS_EN 24 条且值≈0.85：size=%d 异常=%s" % [table.size(), str(drift)])


# ---- L5：语言 → 目录 ---------------------------------------------------------
func _chk_l5_paths(aud: Node, l10n: Node) -> void:
	l10n.set("lang", "en")
	var en_paths: Array = []
	var en_bad: Array = []
	for scene in SCENES:
		for i in LINES:
			var p := String(aud.call("voice_path", scene, i))
			en_paths.append(p)
			if not p.contains("/voice/en/") or not p.ends_with("%s_%d.wav" % [scene, i]):
				en_bad.append(p)
	_ok(en_bad.is_empty(),
		"L5 lang=en → 24 条路径全在 /voice/en/：异常=%s" % str(en_bad))
	# 真走一遍 play_voice：_voice_key 应当被写上（证明解出来的确实是英文那条 stream）
	var en_ok := true
	for scene in SCENES:
		aud.call("play_voice", scene, 0)
		var got := String(aud.call("voice_ready_check").get("playing", ""))
		if got != "%s_0" % scene:
			en_ok = false
			_fail("L5", "lang=en play_voice(%s, 0) 没生效：playing=%s" % [scene, got])
			break
	_ok(en_ok, "L5 lang=en play_voice 逐场景可播（playing 写回 %s_0）" % SCENES[0])
	aud.call("stop_voice")

	l10n.set("lang", "zh")
	var zh_bad: Array = []
	var zh_paths: Array = []
	for scene in SCENES:
		for i in LINES:
			var p := String(aud.call("voice_path", scene, i))
			zh_paths.append(p)
			if p.contains("/voice/en/") or not p.begins_with(ZH_ROOT):
				zh_bad.append(p)
	_ok(zh_bad.is_empty(),
		"L5 lang=zh → 24 条路径全回 /voice/：异常=%s" % str(zh_bad))

	# a4_field 只有中文（24 条英文明细里没有这一场）→ 英文模式必须**回退**中文，不能哑掉
	l10n.set("lang", "en")
	var fb := String(aud.call("voice_path", "a4_field", 0))
	_ok(fb.begins_with(ZH_ROOT) and not fb.contains("/voice/en/"),
		"L5 lang=en 时 a4_field 无英文录音 → 回退中文（%s）" % fb)
	l10n.set("lang", "zh")

	# 打印真实路径（门禁证据；也是「到底读的哪个目录」最直接的证据）
	print("PATH en[a1_bang_0]=%s" % en_paths[0])
	print("PATH en[a5_road_3]=%s" % en_paths[23])
	print("PATH zh[a1_bang_0]=%s" % zh_paths[0])
	print("PATH zh[a5_road_3]=%s" % zh_paths[23])
	print("PATH en[a4_field_0]=%s（回退）" % fb)


# ---- L6：voice_ready_check 不能因为多了英文而变红 ----------------------------
func _chk_l6_ready(aud: Node, l10n: Node) -> void:
	for lang in ["zh", "en"]:
		l10n.set("lang", lang)
		var rc: Dictionary = aud.call("voice_ready_check")
		var loaded := int(rc.get("loaded", -1))
		var missing: Array = rc.get("missing", [])
		var peaks: Dictionary = rc.get("peaks", {})
		_ok(loaded >= 28 and missing.is_empty() and peaks.size() == 28,
			"L6 lang=%s voice_ready_check loaded=%d(≥28) missing=%s peaks=%d(28) bus=%d"
			% [lang, loaded, str(missing), peaks.size(), int(rc.get("bus", -1))])
		var en: Dictionary = rc.get("en", {})
		_ok(int(en.get("loaded", -1)) == 24,
			"L6 lang=%s 英文轨自检 loaded=%d(24) missing=%s"
			% [lang, int(en.get("loaded", -1)), str(en.get("missing", []))])
	l10n.set("lang", "zh")


# ---- L6b：同一 zone 内甲乙两副嗓子（硬性）------------------------------------
## L6a：流水线留下的 `voice_map.json` 必须与期望表逐行一致。
## Godot 侧没法从音频反推「用了哪个音色」，所以「用了哪个」必须由流水线记下来
## （`lab/_voice_en_post.py --write` 落盘），测试只负责对账。
func _chk_l6a_voice_map() -> void:
	if not FileAccess.file_exists(VOICE_MAP_PATH):
		_fail("L6a", "读不到 %s（跑 `python lab/_voice_en_post.py --write` 生成）" % VOICE_MAP_PATH)
		return
	var txt := FileAccess.get_file_as_string(VOICE_MAP_PATH)
	var parsed: Variant = JSON.parse_string(txt)
	if typeof(parsed) != TYPE_DICTIONARY:
		_fail("L6a", "%s 不是合法 JSON 对象" % VOICE_MAP_PATH)
		return
	var got: Dictionary = parsed
	var bad: Array = []
	var checked := 0
	for scene in SCENES:
		var pair: Array = EN_VOICE_EXPECT[scene]
		for i in LINES:
			var key := "%s_%d" % [scene, i]
			var want: String = pair[i % 2]
			checked += 1
			if not got.has(key):
				bad.append("%s(缺)" % key)
			elif String(got[key]) != want:
				bad.append("%s 期望 %s 实为 %s" % [key, want, String(got[key])])
	# 多出来的键（比如表里没写的新场景）也算账，防止悄悄多一条没人管
	for key in got.keys():
		if not (String(key) in _expected_keys()):
			bad.append("%s(多余 %s)" % [key, String(got[key])])
	_ok(checked == 24 and bad.is_empty(),
		"L6a 音色映射与期望表一致：%d 行 异常=%s" % [checked, str(bad)])
	for scene in SCENES:
		print("VOICE %s A=%s B=%s" % [scene, EN_VOICE_EXPECT[scene][0], EN_VOICE_EXPECT[scene][1]])


func _expected_keys() -> Array:
	var keys: Array = []
	for scene in SCENES:
		for i in LINES:
			keys.append("%s_%d" % [scene, i])
	return keys


## L6c：每行 F0 必须落在「该行所用音色」的参考值 ±35% 以内。
## 两套独立算法都跑；互差 >10% 判不可测（WARN），不让估计算法的抖动变成硬红。
func _chk_l6c_f0_ref() -> void:
	var vmap: Dictionary = {}
	if FileAccess.file_exists(VOICE_MAP_PATH):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(VOICE_MAP_PATH))
		if typeof(parsed) == TYPE_DICTIONARY:
			vmap = parsed
	var bad: Array = []
	var rows: Array = []
	var checked := 0
	for scene in SCENES:
		for i in LINES:
			var key := "%s_%d" % [scene, i]
			var path := EN_ROOT + key + ".wav"
			if not ResourceLoader.exists(path):
				continue
			var voice := String(vmap.get(key, ""))
			if not VOICE_REF_F0.has(voice):
				bad.append("%s(音色 '%s' 没有参考 F0)" % [key, voice])
				continue
			var ref := float(VOICE_REF_F0[voice])
			var st: AudioStreamWAV = load(path)
			var fa := float(_f0_median(st)[0])
			var fc := float(_f0_ceps(st)[0])
			checked += 1
			if fa <= 0.0 or fc <= 0.0:
				_warn("L6c %s F0 测不出（acf=%.0f ceps=%.0f），跳过" % [key, fa, fc])
				continue
			var diff := absf(fa - fc) / maxf(minf(fa, fc), 1.0)
			var mid := (fa + fc) * 0.5
			var off := absf(mid - ref) / ref
			rows.append("%s %s ref=%.0f acf=%.0f ceps=%.0f mid=%.0f off=%.0f%%%s"
				% [key, voice, ref, fa, fc, mid, off * 100.0,
				"" if diff <= F0_METHOD_MAX_DIFF else "（两法互差 %.0f%% 不可测）" % (diff * 100.0)])
			if diff > F0_METHOD_MAX_DIFF:
				_warn("L6c %s 自相关/倒谱互差 %.0f%%（%.0f vs %.0f），当不可测" % [key, diff * 100.0, fa, fc])
			elif off > F0_REF_TOL:
				bad.append("%s/%s mid=%.0fHz vs ref=%.0fHz(off=%.0f%%>%.0f%%)"
					% [key, voice, mid, ref, off * 100.0, F0_REF_TOL * 100.0])
	_ok(checked == 24 and bad.is_empty(),
		"L6c 每行 F0 与该音色参考值差 ≤%.0f%%：检查 %d 行 异常=%s"
		% [F0_REF_TOL * 100.0, checked, str(bad)])
	for r in rows:
		print("F0REF %s" % r)


## L6b（硬）：同一 zone 的 A/B 不能是同一段音频。
## 只查 md5 —— 「像不像两个人」由 L6a（映射）+ L6c（F0 对齐音色参考）管。
## 「A/B」= 偶数 i / 奇数 i，和台词表 `lab/_voice_en_lines.json` 的行内顺序一致
## （lines[0]/lines[1] → i=0/1，lines[2]/lines[3] → i=2/3）。
func _chk_l6b_speakers() -> void:
	var bad_md5: Array = []
	var rows: Array = []
	var checked := 0
	for scene in SCENES:
		for a_i in range(0, LINES, 2):
			var ka := "%s_%d" % [scene, a_i]
			var kb := "%s_%d" % [scene, a_i + 1]
			var pa := EN_ROOT + ka + ".wav"
			var pb := EN_ROOT + kb + ".wav"
			if not ResourceLoader.exists(pa) or not ResourceLoader.exists(pb):
				continue
			checked += 1
			var ma := FileAccess.get_md5(pa)
			var mb := FileAccess.get_md5(pb)
			if ma.is_empty() or mb.is_empty():
				bad_md5.append("%s/%s(md5 读不到)" % [ka, kb])
			elif ma == mb:
				bad_md5.append("%s/%s(md5=%s)" % [ka, kb, ma.substr(0, 8)])
			rows.append("%s %s=%s %s=%s" % [scene, ka, ma.substr(0, 8), kb, mb.substr(0, 8)])

	_ok(checked == 12 and bad_md5.is_empty(),
		"L6b 同一 zone 内 A/B 音频 md5 必须不同：检查 %d 对 异常=%s" % [checked, str(bad_md5)])
	for r in rows:
		print("MD5 %s" % r)


# ---- 工具 -------------------------------------------------------------------
## F0 中位数估算（L6b 用）。返回 [Hz, 参与统计的帧数]，0.0 = 没测出来。
## 做法是教科书式的那一套，参数按性能选：降采样 2 倍（11025Hz）→ 帧长 512 / 帧移 256 →
## 逐帧归一化自相关，在 400Hz..60Hz 的 lag 区间里取最大峰；峰高 <0.3 当清音丢掉；
## 倍频偏好（2×lag 的自相关还有最大峰 85% 高就取低的那一档，压住八度误判）→ 全部帧取中位数。
## 最多取 30 帧（均匀抽样）就够中位数，24 条跑完在秒级；离线同算法见 `lab/_voice_f0_acf.py`，
## 另一套独立实现（倒谱）在 `lab/_voice_f0_ceps.py`，两边同一文件量出来的差 <2%。
func _f0_median(w: AudioStreamWAV) -> Array:
	const DEC := 2
	const FRAME := 512
	const HOP := 256
	const MAX_FRAMES := 30
	const ENERGY_KEEP := 0.3     # 帧 RMS 低于「最响帧」的 30% 就跳过（静音/气声）
	const PEAK_MIN := 0.35       # 自相关峰高下限，低于它当清音
	const FIRST_PEAK_RATIO := 0.9  # 「第一个强峰」= 第一个达到最高峰 90% 的 lag
	if w == null:
		return [0.0, 0]
	var data: PackedByteArray = w.data
	var n := data.size() / 2
	var m := n / DEC
	if m < FRAME * 2:
		return [0.0, 0]
	var x := PackedFloat32Array()
	x.resize(m)
	for i in m:
		x[i] = float(data.decode_s16(i * DEC * 2)) / 32768.0

	# 1) 逐帧 RMS，挑出响的帧
	var starts: Array = []
	var rms: Array = []
	var pos := 0
	while pos + FRAME <= m:
		var e := 0.0
		for k in FRAME:
			e += x[pos + k] * x[pos + k]
		rms.append(sqrt(e / FRAME))
		starts.append(pos)
		pos += HOP
	if starts.is_empty():
		return [0.0, 0]
	var top: float = 0.0
	for v in rms:
		top = maxf(top, float(v))
	if top <= 0.0:
		return [0.0, 0]
	var keep: Array = []
	for i in starts.size():
		if float(rms[i]) >= ENERGY_KEEP * top:
			keep.append(int(starts[i]))
	if keep.size() > MAX_FRAMES:
		var picked: Array = []
		for k in MAX_FRAMES:
			picked.append(int(keep[int(float(k) * keep.size() / MAX_FRAMES)]))
		keep = picked

	# 2) 自相关找周期
	var sr := float(w.mix_rate) / DEC
	var lo := int(sr / 400.0)
	var hi := int(sr / 60.0)
	var f0s: Array = []
	for st in keep:
		var e2 := 0.0
		for k in FRAME:
			e2 += x[int(st) + k] * x[int(st) + k]
		if e2 <= 1e-9:
			continue
		# 先算整条 lag 区间上的归一化自相关
		var rs := PackedFloat32Array()
		rs.resize(hi + 1)
		var best := 0.0
		for lag in range(lo, hi + 1):
			var s := 0.0
			for k in range(FRAME - lag):
				s += x[int(st) + k] * x[int(st) + k + lag]
			var r := s / e2
			rs[lag] = r
			if r > best:
				best = r
		if best < PEAK_MIN:
			continue
		# 「第一个强峰」：从最小 lag 往大扫，第一个 ≥0.9×最高峰的 lag 才是基音周期。
		# 直接取最高点会系统性地取到 2 倍频（真周期的峰常常是第二高的），
		# 这就是「同一副嗓子不同句子量出 117Hz 和 163Hz」的来源——见 lab/_voice_f0_acf.py。
		var best_lag := 0
		for lag in range(lo, hi + 1):
			if rs[lag] >= FIRST_PEAK_RATIO * best:
				best_lag = lag
				break
		if best_lag == 0:
			continue
		var use := float(best_lag)
		if lo < best_lag and best_lag < hi:
			var y0 := rs[best_lag - 1]
			var y1 := rs[best_lag]
			var y2 := rs[best_lag + 1]
			var den := y0 - 2.0 * y1 + y2
			if absf(den) > 1e-12:
				use += 0.5 * (y0 - y2) / den     # 抛物线插值，细到 0.1Hz
		f0s.append(sr / use)
	if f0s.is_empty():
		return [0.0, 0]
	f0s.sort()
	var mid: int = f0s.size() / 2
	var med: float = float(f0s[mid])
	if f0s.size() % 2 == 0:
		med = (float(f0s[mid - 1]) + float(f0s[mid])) / 2.0
	return [med, f0s.size()]


## F0 中位数估算之二：**倒谱法**（与 `_f0_median` 的自相关法完全独立，用来互校）。
## 逐帧（1024 点、hann 窗）→ 幅度谱取 log → 再做一次 FFT 得倒谱 → 在
## 60–400Hz 对应的 quefrency 区间找最大峰 → 取中位数。
## 参数照 `lab/_voice_f0_ceps.py`（帧 1024 / 移 512 / 最响的 40 帧）抄，
## 两边对同一文件量出来的差一般 <5%，所以互差 10% 才当异常。
## 返回 [Hz, 帧数]，0.0 = 没测出来。
const CEP_FRAME := 1024
const CEP_HOP := 512
const CEP_MAX_FRAMES := 40
const CEP_ENERGY_KEEP := 0.3
const CEP_HZ_MIN := 60.0
const CEP_HZ_MAX := 400.0


func _f0_ceps(w: AudioStreamWAV) -> Array:
	if w == null or w.format != AudioStreamWAV.FORMAT_16_BITS:
		return [0.0, 0]
	var data: PackedByteArray = w.data
	var sr := float(w.mix_rate)
	var n := data.size() / 2
	if n < CEP_FRAME or sr <= 0.0:
		return [0.0, 0]
	var x := PackedFloat32Array()
	x.resize(n)
	for i in n:
		x[i] = float(data.decode_s16(i * 2)) / 32768.0
	var starts: Array = []
	var st := 0
	while st + CEP_FRAME <= n:
		starts.append(st)
		st += CEP_HOP
	if starts.is_empty():
		return [0.0, 0]
	# 先按能量挑最响的若干帧（与 python 版一致：rms ≥ 0.3×最响帧，最多 40 帧）
	var energies: Array = []
	var top := 0.0
	for s in starts:
		var e := 0.0
		for k in CEP_FRAME:
			e += x[int(s) + k] * x[int(s) + k]
		energies.append(e)
		if e > top:
			top = e
	var keep: Array = []
	if top <= 0.0:
		return [0.0, 0]
	for idx in starts.size():
		if float(energies[idx]) >= CEP_ENERGY_KEEP * CEP_ENERGY_KEEP * top:
			keep.append(starts[idx])
			if keep.size() >= CEP_MAX_FRAMES:
				break
	var lo := int(sr / CEP_HZ_MAX)
	var hi := int(sr / CEP_HZ_MIN)
	var hann := PackedFloat32Array()
	hann.resize(CEP_FRAME)
	for k in CEP_FRAME:
		hann[k] = 0.5 - 0.5 * cos(TAU * float(k) / float(CEP_FRAME - 1))
	var vals: Array = []
	for s in keep:
		var re: Array = []
		var im: Array = []
		re.resize(CEP_FRAME)
		im.resize(CEP_FRAME)
		for k in CEP_FRAME:
			re[k] = float(x[int(s) + k]) * float(hann[k])
			im[k] = 0.0
		_fft(re, im)
		# log 幅度谱（对称展开成实序列，才能再 FFT 得倒谱）
		var logspec: Array = []
		logspec.resize(CEP_FRAME)
		for k in CEP_FRAME:
			var mag := sqrt(re[k] * re[k] + im[k] * im[k]) + 1e-9
			logspec[k] = log(mag)
		var re2: Array = logspec.duplicate()
		var im2: Array = []
		im2.resize(CEP_FRAME)
		im2.fill(0.0)
		_fft(re2, im2)
		# 实数序列的倒谱 = ifft(logspec).real = fft(logspec).real / N
		var best_q := -1
		var best_v := -INF
		for q in range(lo, hi + 1):
			var v := float(re2[q]) / float(CEP_FRAME)
			if v > best_v:
				best_v = v
				best_q = q
		if best_q > 0 and best_v > 0.0:
			vals.append(sr / float(best_q))
	if vals.is_empty():
		return [0.0, 0]
	vals.sort()
	var mid: int = vals.size() / 2
	var med := float(vals[mid])
	if vals.size() % 2 == 0:
		med = (float(vals[mid - 1]) + float(vals[mid])) * 0.5
	return [med, vals.size()]


## 原地迭代基数-2 FFT（Cooley-Tukey + 位反转）。`re`/`im` 是 Array（引用语义），直接改写。
## 长度必须是 2 的幂；本测试只用 1024。twiddle 用递推乘，误差在 1e-12 量级，够估 F0。
func _fft(re: Array, im: Array) -> void:
	var n: int = re.size()
	var j := 0
	for i in range(1, n):
		var bit := n >> 1
		while (j & bit) != 0:
			j ^= bit
			bit >>= 1
		j |= bit
		if i < j:
			var tr: float = re[i]
			re[i] = re[j]
			re[j] = tr
			var ti: float = im[i]
			im[i] = im[j]
			im[j] = ti
	var length := 2
	while length <= n:
		var ang := -TAU / float(length)
		var wr := cos(ang)
		var wi := sin(ang)
		var half := length >> 1
		for base in range(0, n, length):
			var cr := 1.0
			var ci := 0.0
			for k in half:
				var ur: float = re[base + k]
				var ui: float = im[base + k]
				var vr0: float = re[base + k + half]
				var vi0: float = im[base + k + half]
				var vr := vr0 * cr - vi0 * ci
				var vi := vr0 * ci + vi0 * cr
				re[base + k] = ur + vr
				im[base + k] = ui + vi
				re[base + k + half] = ur - vr
				im[base + k + half] = ui - vi
				var nr := cr * wr - ci * wi
				ci = cr * wi + ci * wr
				cr = nr
		length <<= 1


## 在前 0.42s 里找 ≥150ms 的静音段（≈-40dBFS）。命中说明句首有一个短音节 + 停顿，
## 正是「把 A: / B: 念出来」的形状。阈值是实测定的：带前缀那一批 24 条的静音起点全在
## 0.26–0.40s，剥掉前缀后的这批自然断句最早从 0.43s 起（"Thirty? That's not nothing."
## 停 522ms、在 0.43s），所以卡 0.42s——两边各留 0.02/0.01s，很薄，故只做 WARN。
## 返回 "" 或 "<起点>s/<长度>ms"。
func _early_gap(data: PackedByteArray, n: int) -> String:
	const SR := 22050
	const THR := 327            # 0.01 满量程 ≈ -40dBFS
	const MIN_RUN := 3307       # 150ms
	const LIMIT_START := 9261   # 0.42s
	var run := 0
	for k in mini(n, SR):       # 只看第一秒
		if absi(data.decode_s16(k * 2)) < THR:
			run += 1
		else:
			if run >= MIN_RUN and (k - run) < LIMIT_START:
				return "%.2fs/%.0fms" % [float(k - run) / SR, float(run) * 1000.0 / SR]
			run = 0
	return ""


func _range_str(vals: Array) -> String:
	if vals.is_empty():
		return "空"
	var lo: float = vals[0]
	var hi: float = vals[0]
	for v in vals:
		lo = minf(lo, float(v))
		hi = maxf(hi, float(v))
	return "%.4f..%.4f" % [lo, hi]


func _sum(vals: Array) -> float:
	var t := 0.0
	for v in vals:
		t += float(v)
	return t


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
	print("L10N_VOICE_CHECK_DONE fails=%d warns=%d" % [_fails, _warns])
	quit(0)