extends SceneTree

## 家具碰撞缓存作废门禁（2026-11-29）。
##
## 背景：墙基暗龛这类隐藏家具在玩家收集到对应线索之前不进 `furniture_rects()`；
## 收集成功那一瞬间它才「现身」（并变成实心）。而 `timeline._furniture_layers(fi)`
## 是按帧缓存的 —— 收集路径（`main.gd` 的 `_do_inspect` / `_try_open_diary`）原先
## 完全不碰 timeline，于是出现「画面里墙基那块出来了、人却走不过去」，
## 直到玩家跳帧或重开游戏。
##
## 本文件只验这件事：
##   F1 未收集时，暗龛格中心不挡家具
##   F2 收集后**不**作废缓存 ⇒ 仍旧不挡（证明缓存确实是脏的，不是碰巧对）
##   F3 `invalidate_furniture_cache()` 之后同一格变挡
##   F4 作废后其余家具数量仍是「原数 + 1」（不是把整层清空）
##   F5 测试结束把 EvidenceStore 还原，仓库里不留脏存档
##
## 跑法：cmd /c "\"<godot>\" --headless --path . -s res://_mdtest/furn_cache_check.gd > lab\_out_fc.txt 2>&1"

const Timeline = preload("res://scripts/timeline.gd")
const EvidenceStore = preload("res://scripts/evidence_store.gd")

const KEY := "mill::账桌"
const HOUSE_ID := "mill_a2"
const SNAP := "user://_furncache_snap.json"
const SNAP_FALLBACK := "res://.furncache_snap.json"

var fails := 0
var total := 0


func _ok(cond: bool, msg: String) -> void:
	total += 1
	if cond:
		print("PASS " + msg)
	else:
		fails += 1
		print("FAIL " + msg)


func _initialize() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FURN_CACHE_DONE fails=1")
		quit(1)
		return

	# 找到放 mill_a2 的帧
	var fi := -1
	var hpos := Vector2.ZERO
	for i in tl.frames.size():
		for s in tl.frames[i].shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) == "house" and String(sd.get("id", "")) == HOUSE_ID:
				fi = i
				var sp: Array = sd.get("pos", [0, 0])
				hpos = Vector2(float(sp[0]), float(sp[1]))
				break
		if fi >= 0:
			break
	if fi < 0:
		print("FAIL 帧表里找不到 %s" % HOUSE_ID)
		print("FURN_CACHE_DONE fails=1")
		quit(1)
		return
	print("FRAME=%d %s pos=%s" % [fi, HOUSE_ID, str(hpos)])

	# 暗龛 rect = 数据 [1,1,1,4] 格
	var niche := Rect2(hpos + Vector2(32, 32), Vector2(32, 128))
	var ctr := niche.get_center()
	print("NICHE_RECT=%s CENTER=%s" % [str(niche), str(ctr)])

	# 状态快照（保存整个存档到临时文件，结束时读回）
	var snap := ""
	if EvidenceStore.save(SNAP):
		snap = SNAP
	elif EvidenceStore.save(SNAP_FALLBACK):
		snap = SNAP_FALLBACK
	var was_collected := EvidenceStore.is_collected(KEY)
	# 从干净状态开始：把这张卡摘掉（clear 会清空全部，故只在确实没有别的卡时用）
	if was_collected:
		print("WARN 测试前这张卡已被收集，F1/F2 的「未收集」前提不成立")

	var layers0: Array = tl._furniture_layers(fi)
	var n0 := _count(layers0, HOUSE_ID)
	_ok(not _blocks(layers0, HOUSE_ID, ctr),
		"F1 未收集：暗龛中心 %s 不被家具挡（该栋 %d 件家具）" % [str(ctr), n0])

	# 收集「账桌」/ 因为这张卡若已存在，try_collect 返回 DUPLICATE 但状态一致
	var res := EvidenceStore.try_collect(KEY, "账桌", "测试 · 1951", "测试用", 1951)
	print("COLLECT res=%d is_collected=%s" % [res, str(EvidenceStore.is_collected(KEY))])

	var layers_stale: Array = tl._furniture_layers(fi)
	_ok(not _blocks(layers_stale, HOUSE_ID, ctr),
		"F2 收集后未作废：缓存仍是旧层 ⇒ 依旧不挡（这就是那个 bug）")

	tl.invalidate_furniture_cache()
	var layers1: Array = tl._furniture_layers(fi)
	var n1 := _count(layers1, HOUSE_ID)
	_ok(_blocks(layers1, HOUSE_ID, ctr),
		"F3 作废后：暗龛中心被家具挡（该栋 %d 件）" % n1)
	_ok(n1 == n0 + 1, "F4 只多出暗龛这一件（%d → %d）" % [n0, n1])

	# 还原
	if snap != "":
		EvidenceStore.load(snap)
	_ok(EvidenceStore.is_collected(KEY) == was_collected,
		"F5 存档已还原（账桌卡 collected=%s）" % str(EvidenceStore.is_collected(KEY)))

	# 临时快照用完即删 —— 不许在仓库根目录留 .furncache_snap.json
	for p in [SNAP, SNAP_FALLBACK]:
		if FileAccess.file_exists(p):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(p))

	print("FURN_CACHE_DONE fails=%d total=%d" % [fails, total])
	quit(1 if fails > 0 else 0)


func _count(layers: Array, hid: String) -> int:
	for l in layers:
		var d: Dictionary = l
		if String(d.get("id", "")) == hid:
			return (d.get("rects", []) as Array).size()
	return -1


func _blocks(layers: Array, hid: String, p: Vector2) -> bool:
	for l in layers:
		var d: Dictionary = l
		if String(d.get("id", "")) != hid:
			continue
		for r in d.get("rects", []):
			if (r as Rect2).has_point(p):
				return true
	return false