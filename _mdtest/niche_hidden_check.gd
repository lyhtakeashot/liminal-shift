extends SceneTree

## 暗龛「得知之前不可见」门禁 N1–N5（`docs/PROMPT-niche-hide-exec.md` §4）。
##
## 被测行为：`_ref/houses/houses_data.json` 里磨坊 A2/A3 的「墙基暗龛」带
## `hidden_until: "<账桌证物 key>"`；`house_shape.gd` 的 hotspots() / furniture_rects()
## 在遍历 furniture 时对该字段做条件过滤（未收集 → 不画 / 不可检视 / 不挡路）。
##
## 跑法（本机唯一可用姿势）：
##   cmd /c '"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path . -s res://_mdtest/niche_hidden_check.gd > lab\_out_niche.txt 2>&1'
##
## ⚠️ 控制台是 GBK，中文直接 print 到被重定向的文件里是 UTF-8 字节（用 read 工具看是对的，
##    PowerShell 的 Get-Content 会显示成乱码）。本脚本照旧打中文，因为要贴进 FEEDBACK。
##
## ⚠️ N5：EvidenceStore 是 static，本进程内改了必须还原；本脚本**从不调用 save()**，
##    所以不会造出 `res://.evidence_archive.json`。开跑前后对两个可疑文件做指纹比对。

const HouseShape = preload("res://scripts/house_shape.gd")
const EvidenceStore = preload("res://scripts/evidence_store.gd")

const HOUSES := ["mill_a2", "mill_a3"]
const NICHE_NAME := "墙基暗龛"
const NICHE_SHORT := "暗龛"
const LEDGER := "账桌"
## 数据里的 rect 原值（任务书 §1 N3：收集后必须还是它）。
const WANT_RECT := [1, 1, 1, 4]

## N5 盯的两个文件：测试夹具（**已入库**，绝不能改）与 res:// 回退存档（gitignore，也不能留）。
const GUARD_TRACKED := "res://_mdtest/_evidence_test.json"
const GUARD_FALLBACK := "res://.evidence_archive.json"

var fails := 0
var total := 0
var snapshot: Array = []


func _ok(cond: bool, label: String) -> void:
	total += 1
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _note(msg: String) -> void:
	print("      ---- " + msg)


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	print("=== 暗龛条件渲染门禁 N1–N5 ===")

	# ---- §1 先打印 key（任务书要求：先确认再写进 json，不手拼）----
	var keys := {}
	for hid in HOUSES:
		keys[hid] = EvidenceStore.furniture_key(String(hid), LEDGER)
		print("KEY %s furniture_key(%s) = %s" % [hid, LEDGER, keys[hid]])
	var key_same: bool = keys[HOUSES[0]] == keys[HOUSES[1]]
	_ok(key_same, "N0a 两栋磨坊的「账桌」归一到同一张卡（同族 mill）：%s" % keys[HOUSES[0]])

	# ---- N5 前置：快照 + 文件指纹 ----
	snapshot = EvidenceStore.get_entries()
	var before_count := EvidenceStore.count()
	var before_obs := EvidenceStore.observation_count()
	var ledger_key := String(keys[HOUSES[0]])
	var ledger_pre := EvidenceStore.is_collected(ledger_key)
	var fp_before := _fingerprints()
	_note("EvidenceStore 快照：cards=%d observations=%d" % [before_count, before_obs])
	_note("文件指纹（前）：%s" % str(fp_before))

	# ---- N0b 数据字段与算出来的 key 逐字一致（手拼就会在这里红）----
	for hid in HOUSES:
		var data := _house(String(hid))
		var got := _niche_field(data)
		_ok(got == String(keys[hid]),
			"N0b %s 的 hidden_until = %s（算出 %s）" % [hid, got, keys[hid]])

	# ---- N1 / N2：未收集 ----
	var un_hot := {}
	var un_rect := {}
	var un_named := {}
	for hid in HOUSES:
		var data := _house(String(hid))
		un_hot[hid] = HouseShape.hotspots(data, Vector2.ZERO)
		un_rect[hid] = HouseShape.furniture_rects(data, Vector2.ZERO)
		print("      未收集 %s：hotspots=%d furniture_rects=%d" % [
			hid, (un_hot[hid] as Array).size(), (un_rect[hid] as Array).size()])

	# N1：hotspots 里没有任何标题含「暗龛」的点
	var n1_bad: Array = []
	for hid in HOUSES:
		for h in un_hot[hid]:
			var title := String((h as Dictionary).get("title", ""))
			if title.contains(NICHE_SHORT):
				n1_bad.append("%s/%s" % [hid, title])
	_ok(n1_bad.is_empty(), "N1 未收集：mill_a2/mill_a3 的 hotspots 无「暗龛」（命中 %d：%s）" % [
		n1_bad.size(), str(n1_bad)])

	# N2：furniture_rects 里没有 name=="墙基暗龛" 的条目
	# ⚠️ 任务书 §4 N2 写的是 name=="墙基暗龛"，但 furniture_rects 的 name 字段取的是
	#    `short`（house_shape.gd:512），暗龛的 short 是「暗龛」——照字面写这条**恒真**，
	#    测不出东西。所以 N2 照原样断言一次，另加 N2b 用 short 名断言一次（真判据）。
	var n2_bad: Array = []
	for hid in HOUSES:
		for f in un_rect[hid]:
			if String((f as Dictionary).get("name", "")) == NICHE_NAME:
				n2_bad.append(hid)
	_ok(n2_bad.is_empty(), "N2 未收集：furniture_rects 无 name==\"%s\"（命中 %d：%s）" % [
		NICHE_NAME, n2_bad.size(), str(n2_bad)])

	var n2b_bad: Array = []
	for hid in HOUSES:
		for f in un_rect[hid]:
			var nm := String((f as Dictionary).get("name", ""))
			if nm == NICHE_SHORT or nm == NICHE_NAME:
				n2b_bad.append("%s/%s" % [hid, nm])
	_ok(n2b_bad.is_empty(), "N2b 未收集：furniture_rects 按 short 名也没有「%s」（命中 %d：%s）" % [
		NICHE_SHORT, n2b_bad.size(), str(n2b_bad)])

	# ---- 收集 ----（一间房子的账桌 = 整族同一张卡，收一次两栋都该亮）
	EvidenceStore.clear_new_flags()
	var res := EvidenceStore.try_collect(String(keys[HOUSES[0]]), LEDGER,
		"磨坊 · 1951", "（门禁用占位观察）", 1951)
	_ok(EvidenceStore.is_collected(String(keys[HOUSES[0]])),
		"N3 前置：收集账桌后 is_collected=true（try_collect 返回 %d）" % res)

	# ---- N3：收集后 N1/N2 的点都出现，rect 未变 ----
	var n3_hot := {}
	var n3_rect := {}
	for hid in HOUSES:
		var data := _house(String(hid))
		n3_hot[hid] = HouseShape.hotspots(data, Vector2.ZERO)
		n3_rect[hid] = HouseShape.furniture_rects(data, Vector2.ZERO)
		var hit := 0
		for h in n3_hot[hid]:
			if String((h as Dictionary).get("title", "")).contains(NICHE_SHORT):
				hit += 1
		var got_rect: Variant = _find_rect(n3_rect[hid], NICHE_SHORT)
		var want := Rect2(float(WANT_RECT[0]) * HouseShape.TILE, float(WANT_RECT[1]) * HouseShape.TILE,
			float(WANT_RECT[2]) * HouseShape.TILE, float(WANT_RECT[3]) * HouseShape.TILE)
		_ok(hit == 1, "N3 %s 收集后 hotspots 里「暗龛」出现 1 次（实际 %d）" % [hid, hit])
		_ok(got_rect != null, "N3 %s 收集后 furniture_rects 里有「%s」" % [hid, NICHE_SHORT])
		if got_rect != null:
			_ok((got_rect as Rect2).is_equal_approx(want),
				"N3 %s 收集后 rect = %s（数据 %s → 期望 %s）" % [
					hid, str(got_rect), str(WANT_RECT), str(want)])

	# ---- N4：未收集 / 收集后的条数只差 1 ----
	for hid in HOUSES:
		var d_rect: int = (n3_rect[hid] as Array).size() - (un_rect[hid] as Array).size()
		var d_hot: int = (n3_hot[hid] as Array).size() - (un_hot[hid] as Array).size()
		_ok(d_rect == 1 and d_hot == 1,
			"N4 %s：furniture_rects %d → %d（差 %d）、hotspots %d → %d（差 %d）" % [
				hid, (un_rect[hid] as Array).size(), (n3_rect[hid] as Array).size(), d_rect,
				(un_hot[hid] as Array).size(), (n3_hot[hid] as Array).size(), d_hot])
		# 反向：除去暗龛，其余家具必须一件不少（证明只过滤了它）
		var rest_same := true
		var rest_n := 0
		for f in n3_rect[hid]:
			var nm := String((f as Dictionary).get("name", ""))
			if nm == NICHE_SHORT or nm == NICHE_NAME:
				continue
			rest_n += 1
			if not _has_named(un_rect[hid], nm, (f as Dictionary).get("rect")):
				rest_same = false
		_ok(rest_same, "N4 %s：其余 %d 件家具（名 + rect）与未收集时逐条对上" % [hid, rest_n])

	# ---- N5：还原 + 不留脏文件 ----
	EvidenceStore.clear()
	for card in snapshot:
		var cd: Dictionary = card
		for o in (cd.get("observations", []) as Array):
			var od: Dictionary = o
			EvidenceStore.try_collect(String(cd.get("key", "")), String(od.get("title", "")),
				String(od.get("source", "")), String(od.get("text", "")), int(od.get("year", 0)))
	EvidenceStore.clear_new_flags()
	_ok(EvidenceStore.count() == before_count and EvidenceStore.observation_count() == before_obs,
		"N5a EvidenceStore 已还原：cards %d→%d、observations %d→%d" % [
			before_count, EvidenceStore.count(), before_obs, EvidenceStore.observation_count()])
	_ok(EvidenceStore.is_collected(ledger_key) == ledger_pre,
		"N5b 账桌卡状态与测试前一致（is_collected %s → %s）" % [
			str(ledger_pre), str(EvidenceStore.is_collected(ledger_key))])

	var fp_after := _fingerprints()
	_ok(str(fp_after.get(GUARD_TRACKED)) == str(fp_before.get(GUARD_TRACKED)),
		"N5c %s 未被改动（%s → %s）" % [GUARD_TRACKED,
			str(fp_before.get(GUARD_TRACKED)), str(fp_after.get(GUARD_TRACKED))])
	_ok(str(fp_after.get(GUARD_FALLBACK)) == str(fp_before.get(GUARD_FALLBACK)),
		"N5d %s 未被创建 / 未被改动（%s → %s）" % [GUARD_FALLBACK,
			str(fp_before.get(GUARD_FALLBACK)), str(fp_after.get(GUARD_FALLBACK))])

	print("")
	print("NICHE_HIDDEN_DONE fails=%d total=%d" % [fails, total])
	quit(1 if fails > 0 else 0)


# ---------------------------------------------------------------- 工具

func _house(hid: String) -> Dictionary:
	var data := HouseShape.house(hid)
	if data.is_empty():
		print("      !! houses_data.json 里没有 %s" % hid)
		fails += 1
	return data


## 数据里那件暗龛的 hidden_until 原值（没有这字段 → 空串）。
func _niche_field(data: Dictionary) -> String:
	for f in data.get("furniture", []):
		var fd: Dictionary = f
		if String(fd.get("name", "")) == NICHE_NAME:
			return String(fd.get("hidden_until", ""))
	return ""


## 在 furniture_rects() 的结果里按名字找矩形（找不到 → null）。
func _find_rect(rects: Array, nm: String) -> Variant:
	for f in rects:
		if String((f as Dictionary).get("name", "")) == nm:
			return (f as Dictionary).get("rect")
	return null


## 未收集列表里有没有「同名 + 同 rect」的条目。
func _has_named(rects: Array, nm: String, rect: Variant) -> bool:
	for f in rects:
		var fd: Dictionary = f
		if String(fd.get("name", "")) != nm:
			continue
		if (fd.get("rect") as Rect2).is_equal_approx(rect as Rect2):
			return true
	return false


## 两个可疑文件的指纹：大小 + 内容 md5（不存在 → "absent"）。
## ⚠️ PackedByteArray 在 4.7 没有 hash()，走 Marshalls → base64 → String.md5_text()。
func _fingerprints() -> Dictionary:
	var out := {}
	for p in [GUARD_TRACKED, GUARD_FALLBACK]:
		var path := String(p)
		if not FileAccess.file_exists(path):
			out[path] = "absent"
			continue
		var ba := FileAccess.get_file_as_bytes(path)
		out[path] = "%dB md5=%s" % [ba.size(), Marshalls.raw_to_base64(ba).md5_text()]
	return out