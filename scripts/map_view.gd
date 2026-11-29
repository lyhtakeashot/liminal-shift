extends Control

## M 键全屏大地图（2026-11-29 · minimap-exec §6）。
##
## 和 HUD 右上角那张小地图**同源**：底图都是 `lab/_mk_minimap.py` 从
## `git show HEAD:data/frames.json` + `_ref/houses/houses_data.json` 烘出来的 PNG。
## 区别只有分辨率：
##   · HUD 小地图 400×300（48 世界像素 / 1 图像像素），只有地块 + 河道 + 道路 + 房屋轮廓；
##   · 这张 1200×900（4 世界像素 / 1 图像像素），同样的矢量绘制再跑一遍。
## 大图**不是**小图放大：线宽按比例取（12:1 → 1px，4:1 → 2px），细节密度是真的不同。
##
## 文字**不在图里**（2026-11-29 改）：烘进 PNG 的 9px 中文在 660 高的显示尺寸下只剩
## 约 5px，糊成一团；而且那是中文死字，英文模式下不会变。现在地名全部改成本文件
## 运行时画：15px + 阴影 + 过 `L10nS.l10n_t()`（数据仍是单一中文源），并且做简单避让。
##
## 交互（照 diary_view.gd 的姿势）：
##   · M 打开 / M 或 Esc 关闭（开和关同一个键，与书本的 E 对称）
##   · 打开期间世界是停的 —— 由 `main.gd` 的「停世界」判断统一管，本文件只管自己
##   · 只读：不写 frames.json、不摸存档、不改别人的节点；玩家坐标/朝向由外部灌进来
##
## 为什么朝向不自己算：本文件不知道谁在动。`sync_view()` 收玩家朝向（来自
## `player.facing`），`_pull_from_main()` 每帧只**读**父节点，不改任何人的状态。

## 1200×900 大图（4:1）。键 = frames.json 的 frame id。
const MAPBIG_TEX := {
	"a1_1926": preload("res://assets/ui/mapbig_a1_1926.png"),
	"a2_1951": preload("res://assets/ui/mapbig_a2_1951.png"),
	"a3_1976": preload("res://assets/ui/mapbig_a3_1976.png"),
	"a4_2001": preload("res://assets/ui/mapbig_a4_2001.png"),
	"a5_2026": preload("res://assets/ui/mapbig_a5_2026.png"),
}

## 世界尺寸（与 hud.gd 的 world_extent / frames.json 的 world 一致，4800×3600 = 4:3）
const WORLD_SIZE := Vector2(4800.0, 3600.0)

const BG_COL := Color(0.03, 0.03, 0.03, 0.86)   # 整屏压暗（§6）
const FRAME_COL := Color("#8c7b5e")             # 地图外框
const DOT_COL := Color(0.95, 0.85, 0.60)        # 玩家黄点（与 HUD 小地图同色）
const TEXT_COL := Color(0.85, 0.81, 0.68)
const DIM_COL := Color(0.55, 0.53, 0.48)

## 运行时地名标签（见文件头：烘焙里不再写字）
const LABEL_FS := 15
const LABEL_COL := Color("#e8dfc4")
const LABEL_SHADOW := Color(0.0, 0.0, 0.0, 0.75)
const LABEL_GAP := 2.0          # 两块字的避让间隙
const LABEL_LIFT := 11.0        # 地标名抬到点位上方多少
const NAME_SEP := "·"           # houses_data 的 name：「磨坊 · A1 1926 · 加害方根」
const TITLE_SEP := " · "        # frames.json 的 hotspot title：「老井 · 沥青补丁」

## 数据来源（都**只读**）：frames.json 取帧级热点名，houses_data 取房屋名
const FRAMES_PATH := "res://data/frames.json"
const HouseShapeS = preload("res://scripts/house_shape.gd")
const L10nS = preload("res://scripts/l10n.gd")

const DISPLAY_H := 660.0     # 地图显示高（宽 = H × 4/3 = 880）
const YEAR_FS := 12
const HINT_FS := 12
const HINT := "M / ESC 关闭"

## 合上时通知外面（与 diary_view 的 closed 语义一致）
signal closed

var font: Font = ThemeDB.fallback_font

var open := false
var frame_id := ""
var year := 0
var player_pos := Vector2.ZERO
var player_face := Vector2.UP

## 合上发生在哪一帧：主流程用 just_closed() 防止「M 关掉又立刻被 M 打开」
var _close_frame := -1

## 只读缓存：frames.json 的帧字典、以及每帧的标签表（frame id → Array[{text, pos}]）
var _raw_frames := {}
var _labels_cache := {}


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false


func is_open() -> bool:
	return open


func open_view() -> void:
	open = true
	_pull_from_main()
	visible = true
	queue_redraw()


func close_view() -> void:
	if not open:
		return
	open = false
	visible = false
	_close_frame = Engine.get_process_frames()
	closed.emit()


func just_closed() -> bool:
	return _close_frame == Engine.get_process_frames()


func toggle() -> void:
	if open:
		close_view()
	else:
		open_view()


## 外部灌状态（单测直接用这个，就不必摆一个假 main）：
## 换帧 → 换图；坐标/朝向 → 点与朝向线。重复调用无副作用（值没变就不重画）。
func sync_view(fid: String, yr: int, pos: Vector2, face: Vector2) -> void:
	var dirty := fid != frame_id or yr != year
	if pos.distance_squared_to(player_pos) > 0.0001:
		dirty = true
	frame_id = fid
	year = yr
	player_pos = pos
	if face.length_squared() > 0.0001:
		player_face = face.normalized()
	if dirty:
		queue_redraw()


## 打开期间每帧从父节点（正常游戏里就是 Main）**读**一次当前帧/坐标/朝向。
## 只读：不改 tl、不改 player、不改 HUD。
func _process(_delta: float) -> void:
	if open:
		_pull_from_main()


func _pull_from_main() -> void:
	var main := get_parent()
	if main == null:
		return
	var tl = main.get("tl")
	if tl == null:
		return
	var fid := ""
	var yr := 0
	var f = tl.current()
	if f != null:
		fid = String(f.id)
		yr = int(f.year)
	var pos: Vector2 = tl.char_pos
	var face: Vector2 = player_face
	var pl = main.get("player")
	if pl != null:
		var fv = pl.get("facing")
		if fv is Vector2:
			face = fv
	sync_view(fid, yr, pos, face)


## 世界坐标 → 地图上的点（与 hud.minimap_point() 同一套夹取规则，只是框不同）
func map_point(world_pos: Vector2, r: Rect2) -> Vector2:
	var t := Vector2(
		clampf(world_pos.x / WORLD_SIZE.x, 0.0, 1.0),
		clampf(world_pos.y / WORLD_SIZE.y, 0.0, 1.0))
	return r.position + t * r.size


## 地图在屏幕上的位置：高 DISPLAY_H、按 4:3 定宽、居中（§6）
func map_rect(view_size: Vector2) -> Rect2:
	var h := minf(DISPLAY_H, view_size.y - 40.0)
	var w := h * WORLD_SIZE.x / WORLD_SIZE.y
	return Rect2((view_size.x - w) * 0.5, (view_size.y - h) * 0.5, w, h)


func texture() -> Texture2D:
	if MAPBIG_TEX.has(frame_id):
		return MAPBIG_TEX[frame_id]
	if MAPBIG_TEX.is_empty():
		return null
	return MAPBIG_TEX[MAPBIG_TEX.keys()[0]]


## ---- 地名标签（运行时画，见文件头） ------------------------------------------

## 懒加载 frames.json 的原始帧数据（只读）。解析不出来就不画名字，
## 底图照旧 —— 名字是锦上添花，不能拖垮地图本身。
func _load_raw_frames() -> void:
	if not _raw_frames.is_empty():
		return
	var f := FileAccess.open(FRAMES_PATH, FileAccess.READ)
	if f == null:
		return
	var data = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(data) != TYPE_DICTIONARY:
		return
	for fr in (data.get("frames", []) as Array):
		if typeof(fr) == TYPE_DICTIONARY:
			_raw_frames[String((fr as Dictionary).get("id", ""))] = fr


## 某一帧要画的标签：[{text(中文原文，画的时候再过 l10n), pos(标签中心的世界坐标)}]
func _labels_for(fid: String) -> Array:
	if _labels_cache.has(fid):
		return _labels_cache[fid]
	_load_raw_frames()
	var out: Array = []
	var fr = _raw_frames.get(fid, null)
	if fr == null:
		_labels_cache[fid] = out
		return out
	var fd: Dictionary = fr

	# 房屋名：houses_data 的 name 只取第一段（「磨坊 · A1 1926 · 加害方根」→「磨坊」）
	for s in (fd.get("shapes", []) as Array):
		if typeof(s) != TYPE_DICTIONARY:
			continue
		var sd: Dictionary = s
		if String(sd.get("type", "")) != "house":
			continue
		var h: Dictionary = HouseShapeS.house(String(sd.get("id", "")))
		var txt := String(h.get("name", "")).split(NAME_SEP)[0].strip_edges()
		if txt == "":
			continue
		out.append({"text": txt, "pos": _house_center(sd, h)})

	# 地标名：帧级热点 title 的第一段（「老井 · 沥青补丁」→「老井」）。
	# 带 diary 字段的是书页/室内热点，不是地标，跳过。
	for hs in (fd.get("hotspots", []) as Array):
		if typeof(hs) != TYPE_DICTIONARY:
			continue
		var hd: Dictionary = hs
		if String(hd.get("diary", "")) != "":
			continue
		var t := String(hd.get("title", "")).split(TITLE_SEP)[0].strip_edges()
		if t == "":
			continue
		var pp: Array = hd.get("pos", [0, 0])
		if pp.size() < 2:
			continue
		out.append({"text": t,
			"pos": Vector2(float(pp[0]), float(pp[1]) - LABEL_LIFT)})

	_labels_cache[fid] = out
	return out


## 房屋在世界里的中心：pos + lot 左上角 × 32，尺寸 = lot 格数 × 32（同 house_shape.gd:462）
func _house_center(shape_dict: Dictionary, house_dict: Dictionary) -> Vector2:
	var op: Array = shape_dict.get("pos", [0, 0])
	var ox := float(op[0]) if op.size() >= 1 else 0.0
	var oy := float(op[1]) if op.size() >= 2 else 0.0
	var lot: Array = house_dict.get("lot", [])
	if lot.size() < 4:
		return Vector2(ox, oy)
	var x0 := float(lot[0])
	var y0 := float(lot[1])
	var col := float(lot[2]) - x0 + 1.0
	var row := float(lot[3]) - y0 + 1.0
	return Vector2(ox + x0 * 32.0 + col * 16.0, oy + y0 * 32.0 + row * 16.0)


## 画标签：出框的不画、跟已画的撞上的不画（宁可少一个也不叠成一坨）
func _draw_labels(r: Rect2) -> void:
	var labels := _labels_for(frame_id)
	if labels.is_empty():
		return
	var placed: Array[Rect2] = []
	for item in labels:
		var d: Dictionary = item
		var txt := L10nS.l10n_t(String(d.get("text", "")))
		if txt == "":
			continue
		var tw := font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_FS).x
		var th := float(LABEL_FS) + 2.0
		var c := map_point(d.get("pos", Vector2.ZERO), r)
		var box := Rect2(c.x - tw * 0.5, c.y - th * 0.5, tw, th)
		# 出框就不画（地图框外是压暗的世界，字压上去反而看不清）
		if box.position.x < r.position.x or box.end.x > r.end.x:
			continue
		if box.position.y < r.position.y or box.end.y > r.end.y:
			continue
		var clash := false
		for other in placed:
			if other.intersects(box.grow(LABEL_GAP)):
				clash = true
				break
		if clash:
			continue
		placed.append(box)
		var base := Vector2(box.position.x, box.position.y + float(LABEL_FS))
		draw_string(font, base + Vector2(1.0, 1.0), txt,
			HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_FS, LABEL_SHADOW)
		draw_string(font, base, txt,
			HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_FS, LABEL_COL)


func _draw() -> void:
	if not open:
		return
	var vp := size
	if vp.x <= 0.0 or vp.y <= 0.0:
		vp = get_viewport_rect().size
	draw_rect(Rect2(Vector2.ZERO, vp), BG_COL, true)

	var r := map_rect(vp)
	var tex := texture()
	if tex != null:
		draw_texture_rect(tex, r, false)
	draw_rect(r, FRAME_COL, false, 2.0)
	_draw_labels(r)

	# 玩家：5px 黄点 + 朝向线（12px）
	var p := map_point(player_pos, r)
	draw_circle(p, 5.0, DOT_COL)
	draw_line(p, p + player_face * 12.0, DOT_COL, 2.0)

	# 右上角年代 / 右下角操作提示
	var ys := str(year)
	var yw := font.get_string_size(ys, HORIZONTAL_ALIGNMENT_LEFT, -1, YEAR_FS).x
	draw_string(font, Vector2(r.end.x - yw, r.position.y - 8.0), ys,
		HORIZONTAL_ALIGNMENT_LEFT, -1, YEAR_FS, TEXT_COL)
	var hw := font.get_string_size(HINT, HORIZONTAL_ALIGNMENT_LEFT, -1, HINT_FS).x
	draw_string(font, Vector2(r.end.x - hw, r.end.y + 18.0), HINT,
		HORIZONTAL_ALIGNMENT_LEFT, -1, HINT_FS, DIM_COL)


## 键位：M 开 / M·Esc 关。开着时把别的键也吃掉一半（方向键不给世界），
## 世界的「停」本身由 main.gd 的停世界判断负责，这里只保证不重复开合。
func _input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var k := event as InputEventKey
	if not k.pressed or k.echo:
		return
	if open:
		if k.keycode == KEY_M or k.keycode == KEY_ESCAPE:
			close_view()
			get_viewport().set_input_as_handled()
		return
	if k.keycode != KEY_M:
		return
	# 别的浮层开着时不开图（一次只开一个，与 diary_view 的 E 同规矩）
	if _other_overlay_open():
		return
	open_view()
	get_viewport().set_input_as_handled()


## 兄弟浮层是否已经开着（只读 is_open()，不碰它们的状态）
func _other_overlay_open() -> bool:
	var main := get_parent()
	if main == null:
		return false
	for key in ["archive", "diary", "ending_form"]:
		var o = main.get(key)
		if o != null and o.has_method("is_open") and bool(o.call("is_open")):
			return true
	return false