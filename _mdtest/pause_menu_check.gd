extends SceneTree

## 暂停 / 设置菜单门禁（2026-12-01）
##
## P1 Esc 打开 / 再 Esc 关闭，打开时树是暂停的
## P2 打开时按住方向键 60 帧，玩家坐标不动
## P3 菜单里切语言：L10n 变、菜单文案变、HUD 检视卡跟着变；关掉菜单仍是英文
## P4 user://settings.cfg 的 ui/lang 被写（沙箱不可写就打 SKIP，不判失败）
## P5 浮层（档案 / 日记）开着时 Esc 不弹暂停菜单；「Esc 合书」也不许顺手弹
##
## 跑法：
##   godot --headless --path . -s res://_mdtest/pause_menu_check.gd
##
## ⚠️ 日志只打 ASCII：这台机器的控制台是 GBK，中文在重定向里会变乱码。
## `Failed to open user://logs` 之类是沙箱噪声，不是失败。
##
## 为什么用两种按键姿势（别混）：
##   · main.gd 的 Esc 是**轮询** Input.is_action_pressed ⇒ 用 Input.action_press/release
##     改动作状态（push_input 不更新 Input 的动作状态，它改不到轮询）；
##   · 暂停菜单的 Esc 是 **_unhandled_input** 事件 ⇒ 用 root.push_input 派真事件。

const L10nS = preload("res://scripts/l10n.gd")
const MAIN_SCENE := "res://scenes/main.tscn"

var fails := 0
var main: Node = null
var menu: Node = null


func _ok(cond: bool, label: String) -> void:
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	var ps := load(MAIN_SCENE)
	if ps == null:
		_ok(false, "P0 main.tscn loads")
		_finish()
		return
	main = ps.instantiate()
	root.add_child(main)
	await process_frame
	await process_frame
	# 手动驱动主循环：暂停期间引擎根本不会调 main._process，
	# 只有手动调才看得见「move_locked 有没有真挡住」——这是 P2 的核心。
	main.set_process(false)

	menu = main.get("pause_menu")
	_ok(menu != null, "P0 pause_menu built and hung under main")
	if menu == null:
		_finish()
		return
	_ok(not bool(menu.call("is_open")), "P0b pause menu closed at start")

	var hud = main.get("hud")
	var tl = main.get("tl")

	# ── P1 开 / 关 ───────────────────────────────────────────────
	_esc_poll_down()                                    # 主循环轮询看到 Esc
	_ok(bool(menu.call("is_open")), "P1a ESC opens the pause menu")
	_ok(paused, "P1b tree is paused while the menu is open")
	_esc_poll_up()

	_esc_push_key()                                     # 菜单自己的 _unhandled_input
	await process_frame
	_ok(not bool(menu.call("is_open")), "P1c ESC again closes the pause menu")
	_ok(not paused, "P1d tree resumed after close")
	_tick()                                             # 放开键后主循环复位边沿

	# ── P2 冻结 ──────────────────────────────────────────────────
	_esc_poll_down()
	_esc_poll_up()
	_ok(bool(menu.call("is_open")), "P2a menu open for the freeze test")
	var p0: Vector2 = tl.char_pos
	Input.action_press("move_right")
	for i in 60:
		main._process(0.016)
	Input.action_release("move_right")
	_ok(tl.char_pos == p0, "P2b player frozen 60 frames (%.1f,%.1f -> %.1f,%.1f)"
		% [p0.x, p0.y, tl.char_pos.x, tl.char_pos.y])

	# ── P3 语言热切换 ────────────────────────────────────────────
	main.set("_last_hotspot", {"title": "老井", "text": "井口的石板换过三次。"})
	hud.show_hotspot(main.get("_last_hotspot"))
	_ok(str(hud.hotspot_title) == "老井", "P3a HUD hotspot cached in Chinese before switch")

	menu.call("switch_lang")
	_ok(L10nS.l10n_is_en(), "P3b L10n.lang -> en after clicking the language row")
	var resume: Button = menu.get_node("Panel/Body/ResumeButton")
	var lang_btn: Button = menu.get_node("Panel/Body/LangButton")
	var quit_btn: Button = menu.get_node("Panel/Body/QuitButton")
	_ok(resume.text == "Resume", "P3c resume button text -> Resume (got '%s')" % resume.text)
	_ok(lang_btn.text == "Language: English ▼",
		"P3d language row text -> English (got '%s')" % lang_btn.text)
	_ok(str(hud.hotspot_title) == "Old well",
		"P3e HUD hotspot re-translated (got '%s')" % str(hud.hotspot_title))
	_ok(quit_btn.visible == not OS.has_feature("web"),
		"P3f quit button visible == not web")

	_esc_push_key()
	await process_frame
	_ok(not bool(menu.call("is_open")), "P3g menu closed")
	_ok(L10nS.l10n_is_en(), "P3h still en after closing the menu")
	_tick()
	_esc_poll_down()
	_esc_poll_up()
	_ok(bool(menu.call("is_open")) and resume.text == "Resume",
		"P3i reopening keeps English ('%s')" % resume.text)
	menu.call("switch_lang")                            # 回中文，给后面用例一个干净状态
	_ok(not L10nS.l10n_is_en(), "P3j switch back to zh")

	# ── P4 落盘 ──────────────────────────────────────────────────
	# 这台机器的沙箱把 %APPDATA%\Godot\app_userdata 挂成了只读（ACL 只给
	# ReadAndExecute），settings.cfg 读得到、写不进去 ⇒ 落盘断言只能 SKIP。
	# 真机上写这条路是通的（标题页的 T1g 走同一条），所以这里再补一条静态断言：
	# 写盘契约还在 l10n.gd 里，没被谁改掉。
	print("  USER_DIR=%s" % OS.get_user_data_dir())
	var probe := FileAccess.open("user://_pause_probe.tmp", FileAccess.WRITE)
	if probe == null:
		print("SKIP P4 user:// not writable here (env limit, real machine is fine)")
		var src := FileAccess.get_file_as_string("res://scripts/l10n.gd")
		_ok(src.find('set_value("ui", "lang"') >= 0 and src.find("cf.save(SETTINGS_PATH)") >= 0,
			"P4s l10n.gd still writes ui/lang to settings.cfg")
	else:
		probe.store_string("x")
		probe.close()
		DirAccess.remove_absolute("user://_pause_probe.tmp")
		menu.call("switch_lang")                        # zh -> en，立即落盘
		_ok(_disk_lang() == "en", "P4a settings.cfg ui/lang == en (got '%s')" % _disk_lang())
		menu.call("switch_lang")                        # en -> zh
		_ok(_disk_lang() == "zh", "P4b settings.cfg ui/lang back to zh (got '%s')" % _disk_lang())

	_esc_push_key()
	await process_frame
	_tick()

	# ── P5 浮层优先 ──────────────────────────────────────────────
	var archive = main.get("archive")
	archive.call("toggle")
	_tick()
	_ok(bool(archive.call("is_open")), "P5a archive opened for the overlay test")
	_esc_poll_down()
	_ok(not bool(menu.call("is_open")), "P5b ESC with the archive open does NOT open the pause menu")
	_esc_poll_up()
	archive.call("close_archive")
	_tick()

	var diary = main.get("diary")
	diary.call("open_view")
	_tick()                                             # 这一帧记下 overlay_prev = true
	_ok(bool(diary.call("is_open")), "P5c diary opened")
	_esc_push_key()                                     # DiaryView._input 当帧合书
	await process_frame
	_tick()
	_ok(not bool(diary.call("is_open")), "P5d ESC closes the diary")
	_ok(not bool(menu.call("is_open")),
		"P5e closing the diary with ESC does NOT open the pause menu")

	if paused:
		paused = false
	_finish()


# ---- 工具 --------------------------------------------------------------------

func _tick(dt := 0.016) -> void:
	main._process(dt)


## 按住 Esc（只改 Input 的动作状态 → 走 main.gd 的轮询）。
func _esc_poll_down() -> void:
	Input.action_press("ui_cancel")
	_tick()


func _esc_poll_up() -> void:
	Input.action_release("ui_cancel")


## 派一次真的 Esc 键事件（走暂停菜单 / 日记的 _unhandled_input、_input）。
func _esc_push_key() -> void:
	for down in [true, false]:
		var ev := InputEventKey.new()
		ev.keycode = KEY_ESCAPE
		ev.physical_keycode = KEY_ESCAPE
		ev.pressed = down
		root.push_input(ev)


func _disk_lang() -> String:
	var cf := ConfigFile.new()
	if cf.load(L10nS.SETTINGS_PATH) != OK:
		return "<missing>"
	return String(cf.get_value("ui", "lang", "zh"))


func _finish() -> void:
	print("RESULT %s fails=%d" % ["FAIL" if fails > 0 else "OK", fails])
	quit(1 if fails > 0 else 0)