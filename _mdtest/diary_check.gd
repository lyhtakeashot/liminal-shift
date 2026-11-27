extends SceneTree

## F2 · 真假《水簿》按时期分开展示 —— 自检。
##
## 跑法：
##   godot --headless --path . -s res://_mdtest/diary_check.gd     # 只看断言
##   godot            --path . -s res://_mdtest/diary_check.gd     # 断言 + 顺手出两张截图
##
## 断言的核心（任务书 D1）：**翻开哪本书由年代决定，不由代码常量决定。**
##   A1 1926 / A2 1951 = 单页（柜上只有假本，真本还在沈万山身上）
##   A3 1976          = 双本（真本已从暗龛出土，柜上旧油纸本还在）→ 对照
## 剧情依据见 docs/FEEDBACK-fixbatch1-F2.md 的「依据」一节（story.md §5.3 / §5.6）。
##
## ⚠️ 这里用的是**真帧表 + 真 Timeline**（`res://data/frames.json`），不是替身：
##    「哪一帧给哪本书」这个映射就写在 frames.json 的 hotspot.diary 里，
##    拿替身测等于绕过被测对象。
## ⚠️ 翻开书会入档（collect_copy → EvidenceStore.save）。本脚本**测前快照、测后还原**
##    两处存档文件（user:// 与 res:// 的兜底），不污染机器上已有的档案。

const Timeline = preload("res://scripts/timeline.gd")
const DiaryView = preload("res://scripts/diary_view.gd")
const DiaryTexts = preload("res://scripts/diary_texts.gd")
const DiaryMarkup = preload("res://scripts/diary_markup.gd")
const EvidenceStore = preload("res://scripts/evidence_store.gd")

## 三帧（0..2）应有值。A3 之后的书热点不在这张表里管（A4/A5 柜上已无书）。
const EXPECT_DIARY := ["mill_fake", "mill_fake", "mill"]
## 单页模式用来填右页的标题（右页没有原稿，只有一页空白）
const BLANK_TITLE := "原稿缺损"

## 截图输出
const SHOT_DIR := "res://lab/_shots"

var fails := 0


## 被测界面的宿主：`diary_view` 只会用 `get_parent().tl` / `.hearsay` 两样东西，
## 所以给它一个最小的假 main（而不是整个 main.tscn）。
class Host extends Control:
	var tl = null
	var hearsay = null


func _init() -> void:
	call_deferred("_run")


func _ok(cond: bool, label: String) -> void:
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _run() -> void:
	var snap := _snap_archive()

	var tl = Timeline.new()
	var loaded: bool = tl.load_frames()
	_ok(loaded, "D1-0 真帧表读进来了（res://data/frames.json）")
	if not loaded:
		print("DIARY_CHECK_DONE fails=%d" % (fails + 1))
		_restore_archive(snap)
		quit(1)
		return

	_d1_data(tl)
	_d1_views(tl)
	_d1_single_turn(tl)
	_d1_evidence_texts()
	_d1_key_path(tl)

	# 双本那边的老行为不能被 F2 碰坏（diary_render_check 的 S5 也测这个，这里再钉一次）
	var pair := DiaryTexts.mill_pair()
	_ok(DiaryMarkup.has_kind(DiaryMarkup.parse(String(pair.raw), true), DiaryMarkup.KIND_STRIKE),
		"D1-9 双本年份的真本仍然带涂改（strike）")

	print("DIARY_CHECK_DONE fails=%d" % fails)

	if DisplayServer.get_name() != "headless":
		await _shots(tl)

	_restore_archive(snap)
	# 让 queue_free() 的宿主真的释放掉，别在退出报 ObjectDB 泄漏
	for i in 3:
		await process_frame
	quit(1 if fails > 0 else 0)


# ---- 小工具 --------------------------------------------------------------

## 某一帧里的「书」热点（frames.json 里 diary 热点只有一格，但它不一定是最后一个）
func _diary_hotspot(fd) -> Dictionary:
	for h in fd.hotspots:
		if String(h.get("diary", "")) != "":
			return h
	return {}


## 造一个挂在假 main 下的 DiaryView（尺寸按 1280×720，和实机一致）
func _make_view(tl, frame_index: int) -> Array:
	tl.index = frame_index
	var h := _diary_hotspot(tl.frames[frame_index])
	tl.char_pos = h.get("pos", Vector2.ZERO) as Vector2
	var host := Host.new()
	host.tl = tl
	root.add_child(host)
	var v: Control = DiaryView.new()
	host.add_child(v)
	# DiaryView._ready 会铺成 FULL_RECT（锚点 0/1），那样设 size 会被引擎覆盖回父尺寸，
	# 所以先把锚点收回左上角，再给一个实机尺寸（1280×720），版式才和真机一致。
	v.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	v.size = Vector2(1280.0, 720.0)
	v._layout()
	return [host, v, h]


func _drop(host: Control) -> void:
	host.queue_free()


# ---- D1-1：数据层 —— 帧表里到底写了哪本书 --------------------------------

func _d1_data(tl) -> void:
	var seen: Array = []
	for i in EXPECT_DIARY.size():
		var h := _diary_hotspot(tl.frames[i])
		var id := String(h.get("diary", ""))
		seen.append(id)
		_ok(id == EXPECT_DIARY[i],
			"D1-1 frame#%d %s 的日记热点 = %s（期望 %s）"
				% [i, String(tl.frames[i].id), id, EXPECT_DIARY[i]])
		_ok(String(h.get("title", "")) == "水簿",
			"D1-1 frame#%d 热点标题仍是「水簿」（不会因为换了书就丢热点）" % i)
	print("D1-1 三帧实际值：", seen)

	# 同一个 key 会进同一张卡（档案里不会有「两本《水簿》」）
	var a := DiaryTexts.mill_fake_evidence(1926)
	var b := DiaryTexts.mill_evidence(1976)
	_ok(String(a.key) == String(b.key),
		"D1-1 单页 / 双本收进档案是同一张卡（key 都是 %s）" % String(a.key))


# ---- D1-2..D1-5：三帧各自打开，看摊开的纸 --------------------------------

func _d1_views(tl) -> void:
	# A1 1926
	var r1 := _make_view(tl, 0)
	var v1 = r1[1]
	var opened1: bool = v1.try_open_at(tl)
	_ok(opened1, "D1-2 A1 1926 在柜前能翻开书（try_open_at=true）")
	_ok(int(v1.page_count()) == 1, "D1-2 A1 1926 只摊开 1 张纸（实际 %d）" % int(v1.page_count()))
	_ok(bool(v1.is_single()), "D1-2 A1 1926 是单页模式")
	_ok(String(v1.left_page.title) == "假本 · 誊清",
		"D1-2 A1 左页是假本（标题 %s）" % String(v1.left_page.title))
	_ok(String(v1.right_page.title) == BLANK_TITLE,
		"D1-2 A1 右页标题 %s（没有真本可对照）" % String(v1.right_page.title))
	_ok((v1.right_page.segments as Array).is_empty(),
		"D1-2 A1 右页一个段都没有（不伪造真本内容）")
	_ok(int(v1.right_page.page_count()) == 1 and String(v1.right_page.page_text()) == "1 / 1",
		"D1-2 A1 右页是一张空白纸（%s）" % String(v1.right_page.page_text()))
	_ok((v1.left_page.segments as Array).size() > 0, "D1-2 A1 左页确实有正文")
	_drop(r1[0])

	# A2 1951 —— 与 A1 同一条口径（真本仍在沈万山身上，`story.md:348-357`）
	var r2 := _make_view(tl, 1)
	var v2 = r2[1]
	_ok(bool(v2.try_open_at(tl)), "D1-3 A2 1951 能翻开书")
	_ok(int(v2.page_count()) == 1, "D1-3 A2 1951 只摊开 1 张纸（实际 %d）" % int(v2.page_count()))
	_ok(bool(v2.is_single()) and String(v2.right_page.title) == BLANK_TITLE,
		"D1-3 A2 1951 仍是单页 + 右页「%s」" % BLANK_TITLE)
	_drop(r2[0])

	# A3 1976 —— 真本出土，恢复两本并排
	var r3 := _make_view(tl, 2)
	var v3 = r3[1]
	_ok(bool(v3.try_open_at(tl)), "D1-4 A3 1976 能翻开书")
	_ok(int(v3.page_count()) == 2, "D1-4 A3 1976 摊开 2 张纸（实际 %d）" % int(v3.page_count()))
	_ok(not bool(v3.is_single()), "D1-4 A3 1976 不是单页模式")
	_ok(String(v3.right_page.title) == "真本 · 原稿",
		"D1-4 A3 右页是真本（标题 %s）" % String(v3.right_page.title))
	_ok((v3.right_page.segments as Array).size() > 0, "D1-4 A3 右页灌进真本正文了")
	_ok(DiaryMarkup.has_kind(v3.right_page.segments, DiaryMarkup.KIND_STRIKE),
		"D1-4 A3 右页有涂改（strike 段）——真本的特征")
	_ok(not DiaryMarkup.has_kind(v3.left_page.segments, DiaryMarkup.KIND_STRIKE),
		"D1-4 A3 左页没有涂改——假本的特征")
	_ok(v3.left_page.is_raw_book == false and v3.right_page.is_raw_book == true,
		"D1-4 A3 纸色仍跟着真假本走")
	_drop(r3[0])


# ---- D1-6：单页模式翻页不会翻到空气 ---------------------------------------

func _d1_single_turn(tl) -> void:
	var r := _make_view(tl, 0)
	var v = r[1]
	v.try_open_at(tl)
	# 把纸压小，逼出多页（否则左页可能本来就只有一页，翻不动）
	v.left_page.size = Vector2(470.0, 300.0)
	v.right_page.size = Vector2(470.0, 300.0)
	var left_pages := int(v.left_page.page_count())
	_ok(left_pages >= 2, "D1-6 左页被压小后有多页可翻：%d 页" % left_pages)

	v.turn(1)
	_ok(int(v.left_page.page_index()) == 1, "D1-6 翻一页后左页到第 2 页")
	_ok(int(v.right_page.page_index()) == 0 and int(v.right_page.page_count()) == 1,
		"D1-6 右页（空白页）不跟着翻，仍在第 1 页（%s）" % String(v.right_page.page_text()))

	v.turn(-1)
	_ok(int(v.left_page.page_index()) == 0, "D1-6 翻回来左页回第 1 页")
	_ok(int(v.right_page.page_index()) == 0, "D1-6 右页依旧第 1 页")
	_drop(r[0])


# ---- D1-7：证物摘要的措辞（单页年代不许提前泄底）--------------------------

func _d1_evidence_texts() -> void:
	var f := String(DiaryTexts.mill_fake_evidence(1926).text)
	var t := String(DiaryTexts.mill_evidence(1976).text)
	print("D1-7 单页摘要 = ", f)
	print("D1-7 双本摘要 = ", t)

	_ok(f.find("暗龛") < 0, "D1-7 单页摘要不提「暗龛」（A2 空龛是暗示不是答案，story.md:359）")
	_ok(f.find("对照") < 0, "D1-7 单页摘要不提「对照」（那年代柜上没有第二本）")
	_ok(f.find("只有这一本") >= 0, "D1-7 单页摘要明说柜上只有这一本")
	_ok(t.find("涂改") >= 0 and t.find("对照") >= 0, "D1-7 双本摘要仍讲涂改 / 对照")


# ---- D1-8：关闭态按 E 的开书路径 -----------------------------------------

func _key(code: int) -> InputEventKey:
	var e := InputEventKey.new()
	e.keycode = code
	e.physical_keycode = code
	e.pressed = true
	return e


func _d1_key_path(tl) -> void:
	# (a) 非 "mill" 的书：视图自己兜底打开（main.gd 的门禁只认 "mill"）
	var r := _make_view(tl, 0)
	var v = r[1]
	_ok(not v.is_open(), "D1-8 书一开始是合着的")
	v._input(_key(KEY_E))
	_ok(bool(v.is_open()), "D1-8 A1 按 E 能翻开（main.gd 门禁不认 mill_fake，由视图兜底）")
	_ok(int(v.page_count()) == 1, "D1-8 这样翻开的也是单页")
	# 再按一次 E 合上（开合同键）
	v._input(_key(KEY_E))
	_ok(not v.is_open(), "D1-8 再按 E 合上")
	_drop(r[0])

	# (b) "mill" 仍旧交给 main.gd —— 视图**不许**在这里抢开，否则 A3 会有两份实现
	var r2 := _make_view(tl, 2)
	var v2 = r2[1]
	v2._input(_key(KEY_E))
	_ok(not v2.is_open(), "D1-8 A3 的 E 不由视图接管（mill 仍走 main.gd 原路）")
	_drop(r2[0])

	# (c) 站在别处按 E 什么都不开
	var r3 := _make_view(tl, 0)
	var v3 = r3[1]
	tl.char_pos = Vector2(200.0, 200.0)
	v3._input(_key(KEY_E))
	_ok(not v3.is_open(), "D1-8 离书很远按 E 不开书")
	_ok(not bool(v3.try_open_at(tl)), "D1-8 离书很远时 try_open_at 也返回 false")
	_drop(r3[0])

	# (d) 认不出的 book id 一律不开（别让手滑写错的 id 变成「空书」）
	_ok(DiaryTexts.book("").is_empty() and DiaryTexts.book("nope").is_empty(),
		"D1-8 认不出的 book id 返回空字典（不开空书）")
	_ok(not DiaryTexts.book("mill_fake").is_empty() and not DiaryTexts.book("mill").is_empty(),
		"D1-8 两个已知 id 都有内容")


# ---- D4：截图（只在非 headless 下跑）-------------------------------------

func _shots(tl) -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(SHOT_DIR))

	var scene: PackedScene = load("res://scenes/main.tscn")
	if scene == null:
		print("SHOT_FAIL 读不到 scenes/main.tscn")
		fails += 1
		return
	var inst := scene.instantiate()
	root.add_child(inst)
	for i in 10:
		await process_frame

	var tl2 = inst.get("tl")
	var diary = inst.get("diary")
	if tl2 == null or diary == null:
		print("SHOT_FAIL main 里没有 tl / diary")
		fails += 1
		return

	await _shot_frame(inst, tl2, diary, 0, SHOT_DIR + "/f2_diary_a1_1926.png")
	await _shot_frame(inst, tl2, diary, 2, SHOT_DIR + "/f2_diary_a3_1976.png")


## 走到某一帧的账桌前，**用真事件按 E 开书**（A3 那次走 main.gd，A1 那次走视图兜底），
## 然后截图。开不开得起来是断言，不是「反正图里有东西就行」。
func _shot_frame(inst, tl, diary, frame_index: int, path: String) -> void:
	tl.index = frame_index
	var h := _diary_hotspot(tl.frames[frame_index])
	tl.char_pos = h.get("pos", Vector2.ZERO) as Vector2
	inst.call("_refresh_all")
	for i in 3:
		await process_frame

	# 真按一次 E：main.gd 每帧轮询 Input.is_action_just_pressed("inspect")
	var ev := InputEventKey.new()
	ev.keycode = KEY_E
	ev.physical_keycode = KEY_E
	ev.pressed = true
	Input.parse_input_event(ev)
	for i in 6:
		await process_frame
	var ev_up := InputEventKey.new()
	ev_up.keycode = KEY_E
	ev_up.physical_keycode = KEY_E
	ev_up.pressed = false
	Input.parse_input_event(ev_up)
	for i in 4:
		await process_frame

	var via := "real_E"
	if not bool(diary.is_open()):
		# 键盘路没通（-s 跑脚本时输入状态未必干净）⇒ 退到界面 API，并如实记下来
		via = "api_fallback"
		diary.try_open_at(tl)
		for i in 3:
			await process_frame

	var single := "单页" if bool(diary.is_single()) else "双本"
	print("SHOT frame=%d via=%s open=%s mode=%s pages=%d"
		% [frame_index, via, str(bool(diary.is_open())), single, int(diary.page_count())])
	if not bool(diary.is_open()):
		print("SHOT_FAIL 帧 %d 书没翻开" % frame_index)
		fails += 1
		return

	# 书开了之后，main.gd 那一帧的 E 轮询**必须**已经被「书开着 → 停世界」那条 return 挡住，
	# 不能接着跑到 _do_inspect()。判据：_do_inspect 会把热点文本按 landmark_key("水簿") 另建
	# 一张卡（裸「水簿」），而翻书入档走的是「《水簿》」——两张卡在不在就能看出跑没跑。
	_ok(EvidenceStore.is_collected("《水簿》"),
		"SHOT[%d] 翻书那一刻按证物入档了（卡 key=《水簿》）" % frame_index)
	_ok(not EvidenceStore.is_collected(EvidenceStore.landmark_key("水簿")),
		"SHOT[%d] main.gd 的 _do_inspect 没跟着跑（没有多出的裸「水簿」卡）" % frame_index)

	await RenderingServer.frame_post_draw
	var img := root.get_viewport().get_texture().get_image()
	img.save_png(path)
	print("saved ", path, " ", img.get_size())

	diary.close_view()
	for i in 3:
		await process_frame


# ---- 存档快照 / 还原 -----------------------------------------------------

func _snap_archive() -> Dictionary:
	var out := {}
	for p in [EvidenceStore.SAVE_PATH, EvidenceStore.SAVE_FALLBACK]:
		var key := String(p)
		if FileAccess.file_exists(key):
			var f := FileAccess.open(key, FileAccess.READ)
			out[key] = f.get_as_text() if f != null else ""
			if f != null:
				f.close()
		else:
			out[key] = null
	return out


func _restore_archive(snap: Dictionary) -> void:
	for k in snap:
		var path := String(k)
		var body = snap[k]
		if body == null:
			# 原来没有这个文件 ⇒ 本次跑出来的要删掉
			if FileAccess.file_exists(path):
				DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
		else:
			var f := FileAccess.open(path, FileAccess.WRITE)
			if f != null:
				f.store_string(String(body))
				f.close()
	print("ARCHIVE_RESTORED 两处存档已还原")