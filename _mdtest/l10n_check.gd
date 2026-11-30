extends SceneTree

## 英文本地化门禁 L1–L5（`docs/PROMPT-l10n-exec.md` §1.4）。
##
## 跑法：
##   lab\_run.cmd lab\_out_l10n.txt --path . -s res://_mdtest/l10n_check.gd
##   （L5 要先跑八套回归，见 lab\_l10n_l5.ps1 —— 那个脚本现跑现写 lab/_l10n_l5.txt）
##
## ⚠️ 控制台是 GBK：本脚本**只 print ASCII**，一个中文字符都不打印。
##    中文明细写进 `res://lab/_l10n_report.txt`（UTF-8），红了就去看那个文件。
##
## ⚠️ 语言状态是 static（`scripts/l10n.gd` 的 `s_lang`），一次 `-s` 进程里全局共享。
##    本脚本跑完**一定切回 zh 并落盘**，否则后面接着跑的套件会在英文里断言中文。
##
## ⚠️ 为什么不写 `L10n.t()`：`-s` 单测的脚本编译早于 main loop 建立，
##    autoload 全局名那时还没注册（`Compile Error: Identifier not found: L10n`）。
##    门禁必须走 `scripts/l10n.gd` 的 static 入口，才和被测脚本用的是同一份表。

const L10nS = preload("res://scripts/l10n.gd")
const HouseShape = preload("res://scripts/house_shape.gd")
const DiaryTexts = preload("res://scripts/diary_texts.gd")
const EndingReport = preload("res://scripts/ending_report.gd")
const EndingStore = preload("res://scripts/ending_store.gd")
const EndingForm = preload("res://scripts/ending_form.gd")
const EndingOutro = preload("res://scripts/ending_outro.gd")
const TitleScreen = preload("res://scripts/title_screen.gd")
const DiaryView = preload("res://scripts/diary_view.gd")

const FRAMES := "res://data/frames.json"
const HOUSES := "res://_ref/houses/houses_data.json"
const EN_SRC := "res://scripts/l10n_en.gd"
const L5_LOG := "res://lab/_l10n_l5.txt"
const REPORT := "res://lab/_l10n_report.txt"

## L2 要查的中文标点：英文正文里出现任何一个都算没翻干净。
const CN_PUNCT := ["。", "，", "、", "「", "」", "“", "”", "‘", "’", "；", "：", "？", "！",
	"（", "）", "《", "》"]

## hud.gd 里的操作提示（不是 const，所以在这里钉死一份；改了 hud 记得同步这里）。
const HUD_TEXTS := [
	"空间轴 · SPACE",
	"时间轴 · TIME",
	"F11 全屏/小窗",
	"虚化中 · A 往里 / D 往外（W/S 照旧推时间）",
	"虚化中 · A 往里 / D 往外",
	"已经是这一头了",
	"W/S 推时间    SHIFT 回空间轴    E 检视",
	"WASD 走    SHIFT 进时间轴    E 检视",
]

## ending_form.gd 里手写的界面字（同样不是 const，钉一份）。
const FORM_TEXTS := [
	"结案归档表 · 第七十二万三千零一卷",
	"归档员 %s",
	"已填 %d/%d",
	"年份",
	"动机形态",
	"故意形态",
	"1951 案性质",
	"最早一具",
	"埋尸位置",
	"埋葬人数",
	"卷宗 %s",
	"地点 %s",
	"事件 %s",
	"记完之后，二选一",
	"记述（按你填的念）",
]

var fails := 0
var report: Array = []


func _init() -> void:
	call_deferred("_run")


func _ok(cond: bool, label: String) -> void:
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _run() -> void:
	var cases := _collect_cases()
	print("L10N_CHECK cases=%d" % cases.size())

	_l1(cases)
	_l2()
	_l3()
	_l4(cases)
	_l5()

	# 收尾：无论红绿，一定把语言切回中文并落盘。
	L10nS.l10n_set_lang("zh")
	_ok(not L10nS.l10n_is_en(), "L0 收尾：语言已切回 zh（不污染后续套件）")

	_write_report()
	print("L10N_CHECK_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


# ---- 文案清单 --------------------------------------------------------------

## 返回 [[标签, 中文原文, 是否整块(可含换行)], ...]。
## 覆盖：25 个检视点 / 24 句旁听 / 家具线索 + 家具名 / 3 本书全文 + 标题 /
##       结局 3 个变体 + 固定两句 + 出口两段 + 选项表 / 各界面提示。
func _collect_cases() -> Array:
	var out: Array = []
	_cases_hotspots(out)
	_cases_hearsay(out)
	_cases_clues(out)
	_cases_diary(out)
	_cases_options(out)
	_cases_ui(out)
	return out


## 25 个检视点（`data/frames.json` 的 hotspots[].title / .text）。
func _cases_hotspots(out: Array) -> void:
	var d = _json(FRAMES)
	if d == null:
		return
	for fr in (d as Dictionary).get("frames", []):
		var fid := String(fr.get("id", "?"))
		for h in (fr as Dictionary).get("hotspots", []):
			out.append(["hotspot.title %s" % fid, String(h.get("title", "")), false])
			out.append(["hotspot.text %s" % fid, String(h.get("text", "")), false])


## 24 句旁听台词（6 个 zone × 4 句）。
func _cases_hearsay(out: Array) -> void:
	var d = _json(FRAMES)
	if d == null:
		return
	for fr in (d as Dictionary).get("frames", []):
		var fid := String(fr.get("id", "?"))
		for z in (fr as Dictionary).get("hearsay", []):
			var i := 0
			for ln in (z as Dictionary).get("lines", []):
				out.append(["hearsay %s#%d" % [fid, i], String(ln), false])
				i += 1


## 家具线索：`house_shape.gd` 的 CLUE_TEXTS 的全部文案 + 检视框会显示的家具名。
## 老井的标题是拼出来的（`<门牌前缀> · 院里`），这里照抄那条规则。
func _cases_clues(out: Array) -> void:
	var names := _house_names()
	for house_id in HouseShape.CLUE_TEXTS:
		var by_furn: Dictionary = HouseShape.CLUE_TEXTS[house_id]
		for furn in by_furn:
			var nm := String(furn)
			if nm == "老井":
				out.append(["clue.title %s" % house_id,
					"%s · 院里" % _prefix(String(names.get(house_id, ""))), false])
			else:
				out.append(["clue.title %s" % house_id, nm, false])
			var v = by_furn[furn]
			if v is Dictionary:
				for y in v:
					out.append(["clue.text %s/%s/%s" % [house_id, nm, y], String(v[y]), false])
			else:
				out.append(["clue.text %s/%s" % [house_id, nm], String(v), false])


## 3 本书：假本、真本（含 `{{}}` 标记）、周有田往来账 —— 正文整块 + 两个标题。
func _cases_diary(out: Array) -> void:
	var books := [
		["mill_pair", DiaryTexts.mill_pair()],
		["mill_fake_only", DiaryTexts.mill_fake_only()],
		["zhou_pair", DiaryTexts.zhou_pair()],
	]
	for b in books:
		var d: Dictionary = b[1]
		out.append(["book.left_title %s" % b[0], String(d["left_title"]), false])
		out.append(["book.right_title %s" % b[0], String(d["right_title"]), false])
		out.append(["book.fake %s" % b[0], String(d["fake"]), true])
		var raw := String(d["raw"])
		if not raw.strip_edges().is_empty():
			out.append(["book.raw %s" % b[0], raw, true])


## 选项表按名取：`EndingStore.get()` 是实例方法，静态上下文里调不了。
func _option_table(table_name: String) -> Array:
	match table_name:
		"MOTIVES": return EndingStore.MOTIVES
		"INTENTS": return EndingStore.INTENTS
		"CASE_KINDS": return EndingStore.CASE_KINDS
		"EARLIEST": return EndingStore.EARLIEST
		"BURIAL": return EndingStore.BURIAL
		"COUNTS": return EndingStore.COUNTS
		"EXITS": return EndingStore.EXITS
	return []


## 归档表的四个单选表 + 两个出口 —— 这些**选项串**是 EndingStore 的常量，
## 会原样画进格子，所以要逐个翻（存盘仍存中文，只在渲染时翻）。
func _cases_options(out: Array) -> void:
	for table_name in ["MOTIVES", "INTENTS", "CASE_KINDS", "EARLIEST", "BURIAL", "COUNTS", "EXITS"]:
		var arr: Array = _option_table(String(table_name))
		for i in arr.size():
			out.append(["option %s[%d]" % [table_name, i], String(arr[i]), false])


## 结局正文：**必须在英文态现算**。
## `EndingReport.build()` 是在函数内部翻译模板的（`_tr("最早一具：%s。") % 年份`），
## 出来的已经是插值完的整句 —— 拿成品串回表里查必然查不到，只能查「输出里有没有 CJK」。
## 返回 [[标签, 英文成品], ...]。
func _cases_ending_live() -> Array:
	var out: Array = []
	for i in EndingReport.fixed_lines().size():
		out.append(["ending.fixed[%d]" % i, String(EndingReport.fixed_lines()[i])])
	out.append(["ending.exit 已归档", EndingReport.exit_text("已归档")])
	out.append(["ending.exit 存疑", EndingReport.exit_text("存疑")])

	var sts := [
		["jia", {"case_1951": "债务纠纷", "earliest": "1926", "burial": "井下",
			"count": "三", "exit_choice": "已归档", "frame_year": 2026}],
		["yi", {"case_1951": "杀人灭口", "earliest": "1926", "burial": "井下",
			"count": "三", "exit_choice": "存疑", "frame_year": 1951}],
		["bing_empty", {"case_1951": "杀人灭口", "earliest": "", "burial": "",
			"count": "", "exit_choice": "", "frame_year": 1976}],
		["bing_unknown", {"case_1951": "无法确定", "earliest": "无法确定",
			"burial": "补丁下", "count": "无法确定", "exit_choice": "", "frame_year": 2001}],
	]
	for st in sts:
		var tag := String(st[0])
		var rep: Dictionary = EndingReport.build(st[1])
		var lines: Array = rep["lines"]
		for i in lines.size():
			var line := String(lines[i])
			if line.strip_edges().is_empty():
				continue
			out.append(["ending.%s.lines[%d]" % [tag, i], line])
		out.append(["ending.%s.archivist" % tag, String(rep["archivist"])])
		out.append(["ending.%s.place" % tag, String(rep["place"])])
		out.append(["ending.%s.event" % tag, String(rep["event"])])
		var exit_text := String(rep["exit_text"])
		if not exit_text.strip_edges().is_empty():
			out.append(["ending.%s.exit_text" % tag, exit_text])
	return out


## 各界面手写文案（hud 提示、归档表、收束提示、标题页、书页提示）。
func _cases_ui(out: Array) -> void:
	for i in HUD_TEXTS.size():
		out.append(["hud[%d]" % i, String(HUD_TEXTS[i]), false])
	for i in FORM_TEXTS.size():
		out.append(["form[%d]" % i, String(FORM_TEXTS[i]), false])
	out.append(["form.FOOTER_HINT", String(EndingForm.FOOTER_HINT), false])
	out.append(["form.FOOTER_PAUSED", String(EndingForm.FOOTER_PAUSED), false])
	out.append(["outro.HINT", String(EndingOutro.HINT), false])
	out.append(["title.GAME_TITLE", String(TitleScreen.GAME_TITLE), false])
	out.append(["title.GAME_SUBTITLE", String(TitleScreen.GAME_SUBTITLE), false])
	out.append(["title.HINT", String(TitleScreen.HINT), false])
	out.append(["title.LANG_LABEL", String(TitleScreen.LANG_LABEL), false])
	out.append(["title.axis", "时间轴", false])
	# 2026-11-29 重做后的标题页 + 设置浮层：常量改了名，这里跟着点一遍
	out.append(["title.MAIN", String(TitleScreen.TITLE_MAIN), false])
	out.append(["title.NAME", String(TitleScreen.TITLE_NAME), false])
	out.append(["title.start", String(TitleScreen.MENU_START), false])
	out.append(["title.settings", String(TitleScreen.MENU_SETTINGS), false])
	out.append(["title.quit", String(TitleScreen.MENU_QUIT), false])
	out.append(["settings.TITLE", String(TitleScreen.SETTINGS_TITLE), false])
	out.append(["settings.LANG_OPT_ZH", String(TitleScreen.LANG_OPT_ZH), false])
	out.append(["settings.LANG_OPT_EN", String(TitleScreen.LANG_OPT_EN), false])
	out.append(["settings.HINT", String(TitleScreen.SETTINGS_HINT), false])
	out.append(["settings.BACK", String(TitleScreen.BACK), false])
	out.append(["diary_view.HINT", String(DiaryView.HINT), false])


# ---- L1 --------------------------------------------------------------------

## L1：英文模式下，**每一条**玩家看得见的文案都不许含 CJK。
## 缺词条时 `l10n_t()` 回退中文 ⇒ 立刻红 —— 这是本门禁最重要的一条。
##
## 分两批查：
##   ① 中文原文逐条过 `l10n_t()` / `t_block()`（能验证「查得到」）
##   ② 结局区在英文态**现算**（build() 内部翻译，成品串回查无意义），只查输出
func _l1(cases: Array) -> void:
	L10nS.l10n_set_lang("en")

	# 自检：故意没翻译的句子必须被判红，证明检测器不是摆设。
	_ok(_has_cjk(L10nS.l10n_t("这句故意没有翻译")),
		"L1-selftest 未翻译的句子会被判红（检测器有效）")

	var bad_text: Array = []
	var bad_shape: Array = []
	var n := 0
	for c in cases:
		var zh := String(c[1])
		var is_block := bool(c[2])
		var en := L10nS.l10n_block(zh) if is_block else L10nS.l10n_t(zh)
		n += 1
		if en.strip_edges().is_empty() and not zh.strip_edges().is_empty():
			bad_text.append(["EMPTY", String(c[0]), zh])
		elif _has_cjk(en):
			bad_text.append(["CJK", String(c[0]), zh])
		if is_block:
			if en.count("\n") != zh.count("\n"):
				bad_shape.append(["LINECOUNT", String(c[0]), zh])
			# `{{旧|新}}` 是 diary_markup 的标记，翻译必须原样穿过
			if en.count("{{") != zh.count("{{"):
				bad_shape.append(["MARKUP", String(c[0]), zh])

	for c in _cases_ending_live():
		n += 1
		var en2 := String(c[1])
		if en2.strip_edges().is_empty():
			bad_text.append(["EMPTY", String(c[0]), "(live)"])
		elif _has_cjk(en2):
			bad_text.append(["CJK", String(c[0]), en2])

	_ok(bad_text.is_empty(), "L1a 英文模式：%d 条文案无 CJK / 无空值" % n)
	_ok(bad_shape.is_empty(), "L1b 英文模式：多行块行数一致、{{}} 标记未被破坏")
	for b in bad_text:
		report.append("L1 %s | %s | %s" % [b[0], b[1], b[2]])
		print("L1 %s | %s | %s" % [b[0], String(b[1]).substr(0, 60), String(b[2]).substr(0, 60)])
	for b in bad_shape:
		report.append("L1 %s | %s | %s" % [b[0], b[1], b[2]])


# ---- L2 --------------------------------------------------------------------

## L2：表本身干净 —— 无空值、无重复 key、值里没有中文标点、占位符数量对齐。
## 重复 key 只能扫源码（GDScript 字典字面量会把重复键静默吞掉）。
func _l2() -> void:
	var f := FileAccess.open(EN_SRC, FileAccess.READ)
	if f == null:
		_ok(false, "L2 读不到 %s" % EN_SRC)
		return
	var src := f.get_as_text()
	f.close()

	var toks := _lex(src)
	var seen := {}
	var dups: Array = []
	var empties: Array = []
	var puncts: Array = []
	var fmtbad: Array = []
	var n := 0
	for i in toks.size():
		var val := String(toks[i][0])
		var pos := int(toks[i][1])
		# 紧跟冒号的字符串才是 key（值不会紧跟冒号）
		if src.substr(pos + 1, 1) != ":":
			continue
		if i + 1 >= toks.size():
			continue
		var v := String(toks[i + 1][0])
		n += 1
		if seen.has(val):
			dups.append(val)
		seen[val] = true
		if v.strip_edges().is_empty():
			empties.append(val)
		for p in CN_PUNCT:
			if v.contains(p):
				puncts.append(val)
				break
		if val.count("%") != v.count("%"):
			fmtbad.append(val)

	_ok(n > 0 and empties.is_empty(), "L2a 词条 %d 条，无空值" % n)
	_ok(dups.is_empty(), "L2b 无重复 key")
	_ok(puncts.is_empty(), "L2c 英文值里无中文标点")
	_ok(fmtbad.is_empty(), "L2d %%s/%%d 占位符数量与原文一致")
	for k in dups:
		report.append("L2 重复 key | %s" % k)
	for k in empties:
		report.append("L2 空值 | %s" % k)
	for k in puncts:
		report.append("L2 中文标点 | %s" % k)
	for k in fmtbad:
		report.append("L2 占位符 | %s" % k)


# ---- L3 --------------------------------------------------------------------

## L3：`set_lang("en")` 落盘到 `user://settings.cfg`，冷启动 `load()` 记得住。
func _l3() -> void:
	var path := "user://settings.cfg"
	# 沙箱里 `user://`（%APPDATA%）可能整体不可写，此时 L3 无从验证 ——
	# 不能算红灯（真机可写），但也必须显式报出来，不能静默变绿。
	var probe := FileAccess.open("user://_wprobe.tmp", FileAccess.WRITE)
	if probe == null:
		print("SKIP L3a user:// 不可写（环境限制，真机不影响）")
		print("SKIP L3c 同上")
		return
	probe.store_string("1")
	probe.close()
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://_wprobe.tmp"))
	L10nS.l10n_set_lang("zh")
	L10nS.l10n_set_lang("en")

	var cf := ConfigFile.new()
	var err := cf.load(path)
	var saved := String(cf.get_value("ui", "lang", ""))
	_ok(err == OK and saved == "en",
		"L3a set_lang(en) 落盘到 user://settings.cfg（ui/lang=%s）" % saved)

	# 冷启动模拟：内存切回 zh（这一步会把文件写成 zh），再把文件改成 en，
	# 然后只调 load() —— 等于「上次选了英文，这次开游戏」。
	L10nS.l10n_set_lang("zh")
	var cf2 := ConfigFile.new()
	cf2.load(path)
	cf2.set_value("ui", "lang", "en")
	cf2.save(path)
	_ok(not L10nS.l10n_is_en(), "L3b 冷启动前内存是 zh")
	L10nS.l10n_load()
	_ok(L10nS.l10n_is_en(), "L3c load() 之后是 en（重启记得住）")


# ---- L4 --------------------------------------------------------------------

## L4：切回 zh 必须**逐字还原** —— 一条不差、一个标点不差（无损回退）。
func _l4(cases: Array) -> void:
	L10nS.l10n_set_lang("zh")
	var bad := 0
	for c in cases:
		var zh := String(c[1])
		var is_block := bool(c[2])
		var got := L10nS.l10n_block(zh) if is_block else L10nS.l10n_t(zh)
		if got != zh:
			bad += 1
			report.append("L4 不一致 | %s | zh=%s | got=%s" % [String(c[0]), zh, got])
	_ok(bad == 0, "L4 切回 zh：%d 条文案逐字还原（%d 条不一致）" % [cases.size(), bad])


# ---- L5 --------------------------------------------------------------------

## L5：八套回归全绿 + 三个几何基线没动。
## 数据来自 `lab/_l10n_l5.txt`（八套各自 tail 的拼接，由 lab\_l10n_l5.ps1 现跑现写）。
## 文件不在 / 有 fails>0 / 基线数字变了 ⇒ 红。
## L5 认的八套。**全部套件基线都是 fails=0**：一条 FAIL 都不许有。
## 历史备注：`ending_wire_check` 在 bca1423 上曾是 fails=2（a5_2026 的书热点在 3f1d864 里
## 换成了「校史室 · 旧账册」，套件却仍按旧口径找「水簿」）。后续提交把热点口径对齐了，
## 现在日志里是 `PASS a5_2026 水簿热点在账桌北头柜格 (1200.0, 2320.0)` /
## `PASS a5_2026 书热点标题 = 校史室 · 旧账册`，套件本身 fails=0。
## 所以基线由 2 收紧到 0（是收紧，不是放宽）：那两条若再次出现，就是新红。
const L5_SUITES := ["greybox_check", "diary_check", "hearsay_check", "ending_wire_check",
	"npc_check", "sort_check", "asset_draw_check", "scene_bake_check"]
const L5_KNOWN_FAILS := {}
const L5_KNOWN_FAIL_PREFIX: Array = []


func _l5() -> void:
	if not FileAccess.file_exists(L5_LOG):
		_ok(false, "L5a 缺 lab/_l10n_l5.txt（先跑 lab\\_l5.cmd）")
		return
	var f := FileAccess.open(L5_LOG, FileAccess.READ)
	var txt := f.get_as_text()
	f.close()

	# 按 `[suite]` 分段
	var blocks := {}
	var cur := ""
	for ln in txt.split("\n"):
		var line := String(ln).strip_edges()
		if line.begins_with("[") and line.ends_with("]") and line.length() > 2:
			cur = line.substr(1, line.length() - 2)
			blocks[cur] = ""
		elif cur != "":
			blocks[cur] = String(blocks[cur]) + line + "\n"

	var missing: Array = []
	var red: Array = []
	var re_done := RegEx.create_from_string("_CHECK_DONE fails=(\\d+)")
	for suite in L5_SUITES:
		if not blocks.has(suite):
			missing.append(suite)
			continue
		var body := String(blocks[suite])
		if suite == "greybox_check":
			# 这套不打 _CHECK_DONE，只认它的结论行
			if not body.contains("REACH_OK=true") or not body.contains("EXIT_greybox_check=0"):
				red.append("greybox_check: REACH_OK 不是 true")
			continue
		var m := re_done.search(body)
		if m == null:
			red.append("%s: 没有 _CHECK_DONE 行" % suite)
			continue
		var fails := int(m.get_string(1))
		var want := int(L5_KNOWN_FAILS.get(suite, 0))
		if fails != want:
			red.append("%s: fails=%d（基线 %d）" % [suite, fails, want])
		var seen := 0
		for ln2 in body.split("\n"):
			var l2 := String(ln2)
			if not l2.begins_with("FAIL "):
				continue
			seen += 1
			var known := false
			for k in L5_KNOWN_FAIL_PREFIX:
				if l2.begins_with(k):
					known = true
			if not known:
				red.append("%s: 非基线红 %s" % [suite, l2])
		if seen != want:
			red.append("%s: FAIL 行 %d 条（基线 %d 条）" % [suite, seen, want])

	_ok(missing.is_empty(), "L5a 八套回归都跑到了（缺 %d 套）" % missing.size())
	_ok(red.is_empty(), "L5b 回归与基线一致（新红 %d 条）" % red.size())
	# greybox 打的是 JSON 形式的 REACH_MAP，别按 k=v 找。
	# 2026-11-29：三条几何基线不再写死在门禁里，改成读 lab/_greybox_baseline.txt
	# （拆墙格退出碰撞把 to_a5 从 8177 抬到 8237、blocked_at_step 也随之变；身体 28→22
	# 让 blocked 各步计数再变一次。硬数字写在门禁里必然过期，改读基线文件逐位比。）
	var base := _greybox_baseline()
	if base.is_empty():
		_ok(false, "L5c 缺 lab/_greybox_baseline.txt（先跑 _mdtest/furniture_solid_check.gd 生成）")
	else:
		var b_stand := int(base.get("standable", -1))
		var b_a5 := int(base.get("to_a5", -1))
		var b_steps := String(base.get("blocked_at_step", ""))
		_ok(txt.contains("\"standable\": %d" % b_stand),
			"L5c 几何基线 standable=%d 未变（读 lab/_greybox_baseline.txt）" % b_stand)
		_ok(txt.contains("\"to_a5\": %d" % b_a5),
			"L5d 几何基线 to_a5=%d 未变（读 lab/_greybox_baseline.txt）" % b_a5)
		_ok(txt.contains("\"blocked_at_step\": %s" % b_steps),
			"L5e 几何基线 blocked_at_step=%s 未变（读 lab/_greybox_baseline.txt）" % b_steps)
	for m2 in missing:
		report.append("L5 缺 | %s" % m2)
	for r in red:
		report.append("L5 红 | %s" % r)


# ---- 小工具 ----------------------------------------------------------------

## CJK 判定：基本区 + 扩展 A + 兼容区。
## 只列 U+4E00–U+9FFF 不够 —— 「〇」在 U+3007，靠 CN_PUNCT/L4 的字面比对兜住。
func _has_cjk(s: String) -> bool:
	for i in s.length():
		var c := s.unicode_at(i)
		if c >= 0x4E00 and c <= 0x9FFF:
			return true
		if c >= 0x3400 and c <= 0x4DBF:
			return true
		if c >= 0xF900 and c <= 0xFAFF:
			return true
		if c == 0x3007:      # 〇
			return true
	return false


## 极简 GDScript 字符串词法器：跳过注释、解转义。
## 返回 [[值, 结尾引号下标], ...]（下标指向右引号，方便判断后面跟的是不是冒号）。
func _lex(src: String) -> Array:
	var out: Array = []
	var i := 0
	var n := src.length()
	while i < n:
		var c := src[i]
		if c == "#":
			var j := src.find("\n", i)
			i = n if j < 0 else j
		elif c == "\"":
			if src.substr(i, 3) == "\"\"\"":
				var j2 := src.find("\"\"\"", i + 3)
				if j2 < 0:
					break
				out.append([src.substr(i + 3, j2 - i - 3), j2 + 2])
				i = j2 + 3
			else:
				i += 1
				var buf := ""
				while i < n and src[i] != "\"":
					if src[i] == "\\":
						var e := src[i + 1]
						match e:
							"n":
								buf += "\n"
							"t":
								buf += "\t"
							"\"":
								buf += "\""
							"\\":
								buf += "\\"
							_:
								buf += e
						i += 2
					else:
						buf += src[i]
						i += 1
				out.append([buf, i])
				i += 1
		else:
			i += 1
	return out


func _json(path: String) -> Variant:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return null
	var txt := f.get_as_text()
	f.close()
	return JSON.parse_string(txt)


## lab/_greybox_baseline.txt → {standable, to_a5, blocked_at_step, band}（全是字符串，
## 调用方自己转）。文件不存在返回空字典，由 L5c 报红并提示先跑 furniture_solid_check。
func _greybox_baseline() -> Dictionary:
	var out: Dictionary = {}
	var f := FileAccess.open("res://lab/_greybox_baseline.txt", FileAccess.READ)
	if f == null:
		return out
	while not f.eof_reached():
		var line := f.get_line().strip_edges()
		if line.is_empty() or line.begins_with("#"):
			continue
		var eq := line.find("=")
		if eq <= 0:
			continue
		out[line.substr(0, eq).strip_edges()] = line.substr(eq + 1).strip_edges()
	f.close()
	return out


## house id → 门牌名（`磨坊 · A1 1926（…）· 加害方根` 这种）。
func _house_names() -> Dictionary:
	var out := {}
	var d = _json(HOUSES)
	if d == null:
		return out
	for h in (d as Array):
		out[String(h.get("id", ""))] = String(h.get("name", ""))
	return out


## 门牌前缀：「磨坊 · A1 1926（…）」→「磨坊」（老井的标题就是这么拼的）。
func _prefix(name: String) -> String:
	var parts := name.split("·")
	return parts[0].strip_edges() if parts.size() > 0 else name


## 明细写文件（控制台是 GBK，中文一 print 就乱码）。
func _write_report() -> void:
	var head := "l10n_check 明细 | fails=%d\n" % fails
	var body := head
	if report.is_empty():
		body += "（无失败项）\n"
	else:
		for r in report:
			body += String(r) + "\n"
	var f := FileAccess.open(REPORT, FileAccess.WRITE)
	if f != null:
		f.store_string(body)
		f.close()