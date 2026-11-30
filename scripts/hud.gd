extends Control

## 顶部状态条 + 底部时间轴刻度 + 检视出的文字。
## 灰盒阶段把该显示的都摊在屏幕上，方便一眼看出机制对不对。
##
## 布局单位（2026-11-21 TILE 16→32 同时视口翻倍）：
##   下面所有数字都是「640×360 时代的设计值」，写的时候乘 UI。
##   UI = 视口宽 / 640。现在视口 1280×720 → UI = 2.0。
##   以后视口再变，只改 UI 的定义（或者让它从 size 推），坐标表一个字都不用动。

const DESIGN_W := 640.0          # 设计基准宽（640×360 那套坐标的出处）
const UI := 2.0                  # = 当前视口宽 / DESIGN_W

const FONT := int(10 * UI)
const FONT_BIG := int(13 * UI)

const FrameData = preload("res://scripts/frame_data.gd")
# 语言：**不能**直接写 `L10n.t()`——`-s` 单测里 autoload 全局名注册晚于编译。
# 走 l10n.gd 的 static 入口，没有 autoload 也能查到同一份表。
const L10nS = preload("res://scripts/l10n.gd")

# 顶条左上角显示的「年份 · 地点」。**不再显示帧 id**——`a2_1951` 这种内部标识
# 玩家看不懂，是调试期留下的。缺键就只显示年份，不显示空破折号。
const ERA_CAPTION := {
	"a1_1926": "老井 · 坝下",
	"a2_1951": "老井 · 田边",
	"a3_1976": "田垄 · 粮站",
	"a4_2001": "十字路口",
	"a5_2026": "十字路口 · 小学",
}

var font: Font = ThemeDB.fallback_font

var time_mode := false
var index := 0
var frame_max := 0
var year := 0
var frame_id := ""
var hotspot_title := ""
var hotspot_text := ""
var hotspot_visible := false
var phasing := false       # 卡墙虚化中（L17；由 main.gd 按 tl.phasing_changed 灌入）
var bounds_flash := 0.0    # 时间轴到头时的提示闪烁
var axis_flash := 0.0

# ── 小地图（L12/M6）──────────────────────────────────────────
# 世界尺寸按 4800×3600 写死（M7 甲方案已拍板：地图 ×1.5、TILE 仍 32）。
# ⚠️ 若 L11 尚未落地（frames.json 还是 3200×2400），小地图仍按 4800×3600 画框，
#    玩家点会落在左上 2/3 区域 —— 等 L11 落地后自然复原，不用改这里。
var world_extent := Vector2(4800, 3600)
var player_pos := Vector2.ZERO

const MINIMAP_W := 100.0 * UI    # 设计值 100×75 → 实际 200×150（与 4800:3600 同比例 4:3）
const MINIMAP_H := 75.0 * UI
const MINIMAP_MARGIN := 8.0 * UI # 与顶条/右缘的间隙

## 烘焙好的小地图底图（400×300，48 世界像素 / 1 图像素），由 lab/_mk_minimap.py
## 从 `git show HEAD:data/frames.json` + `_ref/houses/houses_data.json` 生成。
## 键 = frames.json 的 frame id。**HUD 仍然不读 frames.json**：这里只有五张贴图。
## 换帧 / 切时代只换这一张底图，几何一律走 minimap_rect()/minimap_point()。
const MINIMAP_TEX := {
	"a1_1926": preload("res://assets/ui/minimap_a1_1926.png"),
	"a2_1951": preload("res://assets/ui/minimap_a2_1951.png"),
	"a3_1976": preload("res://assets/ui/minimap_a3_1976.png"),
	"a4_2001": preload("res://assets/ui/minimap_a4_2001.png"),
	"a5_2026": preload("res://assets/ui/minimap_a5_2026.png"),
}

## 朝向线：不新增「喂朝向」的接口（那要改 main/player），而是拿这一次画图时的
## 玩家位置和上一次比 —— 差值就是「上一次移动增量」，静止时保持上一次的朝向。
var _mm_face := Vector2.UP
var _mm_prev_pos := Vector2.ZERO


## 小地图几何的唯一出处：绘制与测试断言共用，防止两处写歪。
## 落位＝右上角：顶条（36px）下沿 + 16px 间隙；右缘留 16px。
func minimap_rect() -> Rect2:
	return Rect2(size.x - MINIMAP_MARGIN - MINIMAP_W,
		18.0 * UI + MINIMAP_MARGIN, MINIMAP_W, MINIMAP_H)


## 世界坐标 → 小地图上的点（含玩家点/任何标注）。越界世界坐标夹到框内。
func minimap_point(world_pos: Vector2) -> Vector2:
	var r := minimap_rect()
	if world_extent.x <= 0.0 or world_extent.y <= 0.0:
		return r.position
	var t := Vector2(
		clampf(world_pos.x / world_extent.x, 0.0, 1.0),
		clampf(world_pos.y / world_extent.y, 0.0, 1.0))
	return r.position + t * r.size


## 每帧由 main.gd:_process 喂玩家坐标（sync() 的签名不许动 —— 坑 2）。
func sync_player(pos: Vector2) -> void:
	if pos.distance_squared_to(player_pos) < 0.0001:
		return
	player_pos = pos
	queue_redraw()


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func sync(is_time: bool, i: int, fmax: int, f: FrameData) -> void:
	time_mode = is_time
	index = i
	frame_max = fmax
	year = f.year
	frame_id = f.id
	queue_redraw()


func show_hotspot(h: Dictionary) -> void:
	if h.is_empty():
		hotspot_visible = false
		hotspot_title = ""
		hotspot_text = ""
	else:
		hotspot_visible = true
		hotspot_title = L10nS.l10n_t(String(h.get("title", "")))
		hotspot_text = L10nS.l10n_t(String(h.get("text", "")))
	queue_redraw()


## 卡墙虚化开 / 关。虚化是玩家自己的状态，HUD 只把它画成「时间轴上的冷色光环」。
func set_phasing(on: bool) -> void:
	if phasing == on:
		return
	phasing = on
	queue_redraw()


## 已经在时间轴这一头了：底条边缘闪一下，不做位移（house-spec §8.3）。
func flash_bounds() -> void:
	bounds_flash = 1.0
	queue_redraw()


func flash_axis() -> void:
	axis_flash = 1.0
	queue_redraw()


func _process(delta: float) -> void:
	var dirty := false
	if bounds_flash > 0.0:
		bounds_flash = maxf(0.0, bounds_flash - delta * 3.2)
		dirty = true
	if axis_flash > 0.0:
		axis_flash = maxf(0.0, axis_flash - delta * 2.2)
		dirty = true
	if dirty:
		queue_redraw()


func _draw() -> void:
	_draw_top_bar()
	_draw_timeline()
	_draw_hotspot()
	_draw_hint()
	_draw_minimap()


## 小地图：烘焙底图 + 玩家点 + 朝向线。底图来自 MINIMAP_TEX（见上面的常量表），
## 几何仍由 minimap_rect()/minimap_point() 单独决定 —— 贴图只是「铺满这个框」。
## §3.4 采纳：时间轴模式下整体压暗（alpha 1.0 → 0.88），与时间轴收起风格一致。
## 面板不透明（先铺实心底）：半透明会让世界从底下透上来，整块发闷。
func _draw_minimap() -> void:
	var r := minimap_rect()

	# 朝向 = 这一次画图和上一次画图之间的位移（静止时不更新，保持上一次朝向）
	var step := player_pos - _mm_prev_pos
	if step.length_squared() > 0.25:
		_mm_face = step.normalized()
	_mm_prev_pos = player_pos

	var a := 0.88 if time_mode else 1.0
	var tex: Texture2D = null
	if MINIMAP_TEX.has(frame_id):
		tex = MINIMAP_TEX[frame_id]
	elif not MINIMAP_TEX.is_empty():
		# 启动早期 frame_id 还是空串：退回第一帧底图，别画成一块空白
		tex = MINIMAP_TEX[MINIMAP_TEX.keys()[0]]
	# 面板先铺一层实心底：底下是世界（木地板/草地），半透明透上来整块发闷（11-29 实机反馈）
	draw_rect(r, Color(0.06, 0.05, 0.04, 1.0), true)
	if tex != null:
		draw_texture_rect(tex, r, false, Color(1.0, 1.0, 1.0, a))
	else:
		draw_rect(r, Color(0.06, 0.05, 0.04, 0.45 if time_mode else 0.62), true)
	# 深色内边 + 米色外框：让面板有边界感，跟世界分得开
	draw_rect(r, Color("#141110"), false, 1.0 * UI)
	draw_rect(r.grow(1.0 * UI), Color(0.55, 0.48, 0.38, 0.85), false, 1.0 * UI)

	# 年代不画在这里：顶条本来就写着「1926 · a1_1926」，重复还会压住左上角的房子

	var p := minimap_point(player_pos)
	draw_circle(p, 3.0 * UI, Color(0.95, 0.85, 0.60))
	draw_line(p, p + _mm_face * 4.0 * UI, Color(0.95, 0.85, 0.60, 0.9), 1.0 * UI)


func _draw_top_bar() -> void:
	var bar_h := 18.0 * UI
	draw_rect(Rect2(0, 0, size.x, bar_h), Color(0.06, 0.05, 0.04, 0.72), true)
	var axis_name := L10nS.l10n_t("空间轴 · SPACE") if not time_mode else L10nS.l10n_t("时间轴 · TIME")
	var col := Color(0.85, 0.84, 0.78) if not time_mode else Color(0.95, 0.78, 0.62)
	var ty := 13.0 * UI
	var place := L10nS.l10n_t(String(ERA_CAPTION.get(frame_id, "")))
	var stamp := "%d · %s" % [year, place] if place != "" else "%d" % year
	draw_string(font, Vector2(8.0 * UI, ty), stamp,
		HORIZONTAL_ALIGNMENT_LEFT, -1, FONT, Color(0.80, 0.78, 0.70))
	# 居中项：按实际字宽居中，不再用写死的 -42 偏移（换字号后偏移量会错）
	var aw := font.get_string_size(axis_name, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT).x
	draw_string(font, Vector2((size.x - aw) * 0.5, ty), axis_name,
		HORIZONTAL_ALIGNMENT_LEFT, -1, FONT, col)
	var hint := L10nS.l10n_t("F11 全屏/小窗")
	var hw := font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT).x
	draw_string(font, Vector2(size.x - hw - 8.0 * UI, ty), hint,
		HORIZONTAL_ALIGNMENT_LEFT, -1, FONT, Color(0.55, 0.53, 0.48))

	if axis_flash > 0.0:
		var a := axis_flash * 0.5
		draw_rect(Rect2(0, bar_h, size.x, 2.0 * UI), Color(0.95, 0.72, 0.45, a), true)


func _draw_timeline() -> void:
	# 布局：整条 30px（设计值）高，上面放刻度点，最下沿留给操作提示
	var bar_h := 30.0 * UI
	var y := size.y - bar_h
	var alpha := 0.0
	if time_mode:
		alpha = 0.92
	else:
		alpha = 0.28   # §2.3：时间轴 UI 在空间轴模式下收起（但不完全消失，给一点提示）

	draw_rect(Rect2(0, y, size.x, bar_h), Color(0.06, 0.05, 0.04, 0.78 * alpha), true)

	var dot_y := y + 13.0 * UI
	var slot := size.x / float(frame_max + 1)
	# 虚化是「我穿在实体里」，不是「我被撞回来了」：给冷色 + 虚线光环，
	# 不用旧的红环（红环是「顶住了」的语义，L17 已删）。
	var pa := maxf(alpha, 0.55)
	for i in range(frame_max + 1):
		var cx := slot * (float(i) + 0.5)
		var active := i == index
		var r := (3.5 if active else 2.2) * UI
		var c := Color(0.95, 0.80, 0.55, alpha) if active else Color(0.55, 0.52, 0.46, alpha)
		if active and phasing:
			c = Color(0.70, 0.88, 1.0, pa)
		draw_circle(Vector2(cx, dot_y), r, c)
		if active and phasing:
			var rr := r + 5.0 * UI
			for k in 8:
				var ang := TAU * float(k) / 8.0
				draw_circle(Vector2(cx, dot_y) + Vector2(cos(ang), sin(ang)) * rr,
					1.1 * UI, Color(0.70, 0.88, 1.0, 0.85 * pa))

	# 刻度线
	for i in range(frame_max + 2):
		var x := slot * float(i)
		draw_line(Vector2(x, y + 5.0 * UI), Vector2(x, y + 21.0 * UI),
			Color(0.35, 0.33, 0.30, alpha * 0.8), 1.0 * UI)

	# 时间轴到头：底条最下沿闪一条暖色细线（不占时间轴本身的刻度）
	if bounds_flash > 0.0:
		draw_rect(Rect2(0, y + bar_h - 2.0 * UI, size.x, 2.0 * UI),
			Color(0.92, 0.64, 0.45, bounds_flash * 0.6), true)


func _draw_hotspot() -> void:
	if not hotspot_visible or hotspot_text == "":
		return

	var pad := 8.0 * UI
	var line_h := 13.0 * UI
	var w := size.x - 40.0 * UI
	var lines := _wrap(hotspot_text, w - pad * 2.0)
	var h := pad * 2.0 + line_h + float(lines.size()) * line_h
	var x := 20.0 * UI
	var y := size.y - 34.0 * UI - h

	draw_rect(Rect2(x, y, w, h), Color(0.08, 0.07, 0.06, 0.90), true)
	draw_rect(Rect2(x, y, w, h), Color(0.55, 0.48, 0.38, 0.85), false, 1.0 * UI)

	draw_string(font, Vector2(x + pad, y + pad + 9.0 * UI), hotspot_title,
		HORIZONTAL_ALIGNMENT_LEFT, -1, FONT, Color(0.95, 0.82, 0.60))

	var ty := y + pad + 22.0 * UI
	for ln in lines:
		draw_string(font, Vector2(x + pad, ty), String(ln),
			HORIZONTAL_ALIGNMENT_LEFT, -1, FONT, Color(0.86, 0.84, 0.78))
		ty += line_h


func _draw_hint() -> void:
	if hotspot_visible:
		return
	# 放进底部刻度条内部（刻度点画在 y+13，提示字压在最下沿），不占地图区域
	var txt := ""
	var a := 0.9 if time_mode else 0.45
	var col := Color(0.88, 0.86, 0.78, a)
	if phasing:
		# 虚化时提示换成「怎么出来」——这是玩家此刻唯一需要知道的操作
		txt = L10nS.l10n_t("虚化中 · A 往里 / D 往外（W/S 照旧推时间）") if time_mode else L10nS.l10n_t("虚化中 · A 往里 / D 往外")
		col = Color(0.72, 0.90, 1.0, maxf(a, 0.85))
	elif bounds_flash > 0.4:
		txt = L10nS.l10n_t("已经是这一头了")
		col = Color(0.95, 0.74, 0.55, maxf(a, 0.85))
	elif time_mode:
		txt = L10nS.l10n_t("W/S 推时间    SHIFT 回空间轴    E 检视")
	else:
		txt = L10nS.l10n_t("WASD 走    SHIFT 进时间轴    E 检视")
	var w := font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT).x
	draw_string(font, Vector2((size.x - w) * 0.5, size.y - 2.0 * UI), txt,
		HORIZONTAL_ALIGNMENT_LEFT, -1, FONT, col)


## 按字符宽度硬折行。中文没有空格，按累积宽度切最稳。
func _wrap(text: String, max_w: float) -> Array:
	var out: Array = []
	var cur := ""
	for i in text.length():
		var ch := text[i]
		var test := cur + ch
		if font.get_string_size(test, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT).x > max_w and cur != "":
			out.append(cur)
			cur = ch
		else:
			cur = test
	if cur != "":
		out.append(cur)
	return out
