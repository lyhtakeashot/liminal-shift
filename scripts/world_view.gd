extends Control

## 把当前帧的 shapes 直接画出来。没有图片资源、没有场景继承 —— 全是数据。
##
## 时间轴模式下做三件事（HANDOFF §2.3）：
## 1. 去饱和（世界是灰的，角色是唯一有颜色的）
## 2. 轻微色差（红/青各偏 1px 叠一层）
## 3. 暗角收紧
##
## 这些都在 _draw 里做，不用 shader —— 灰盒阶段改一个数就见效。
##
## 2026-11-22 星露谷视觉机制（DECIDE D3/D4 · house-spec §4.8.2）：
## 绘制分两层：
##   背景层 Back   地面 / 河 / 田 / 路 / 房子 lot 底色 / 房间色块 —— 固定顺序，不排序
##   前景层 Front  墙 / 屋顶 / 门洞 / 家具 / 树 / 井 / 玩家 —— **按 sort_y 排序**
##
## 2026-11-23 渲染修正（PROMPT-render-fix-exec §2）：
##   1. 色块树冠**不再上抬**（贴图分支本来就不抬，色块上抬是历史补偿 → A4/A5 的树高一截）。
##   2. 圆的深度键按「立着 / 贴地」分开取（_circle_sort_y）：树取树冠底缘、井取圆盘底缘，
##      不再一刀切 center.y + radius * 0.7。
##   3. 井**恒可见 + 永不挡玩家**：用「补画」实现（_draw_front 的补画 A / B），
##      排序链一个字没动 —— 墙/屋顶/家具/门洞的前后关系和 sort_y 单调性都不受影响。
##
## sort_y = 精灵的**底边（脚那条线）**，不是中心：
##   玩家   position.y + RADIUS * 0.7
##   树     树冠底缘 center.y + radius（树冠不再上抬 ⇒ 冠心 = 圆心）
##   井     圆盘底缘 center.y + radius
##   家具   占地 rect 的底边 rect.end.y
##   墙     该行墙格格子的南沿（= 行号 + 1 格）
##   门     该门格的**北沿**（= 行号，L9：原为南沿，与墙同值导致「门盖人 + 门压墙」）
##   屋顶   wings 的南沿
##
## 玩家画在 world_view 里（player.gd 只剩状态载体）：z_index 插不进 `_draw()` 内部顺序，
## 靠节点 z_index 做遮挡在兄弟节点（WorldView / Player）之间根本做不到。
##
## 为什么墙要**按行**拆开排：
##   一栋房子如果只当一个整体（sort_y = 屋体南沿），那么「玩家站在隔断南边」时，
##   整栋（含隔断）都排在玩家后面 → 隔断会把玩家盖住，明明玩家在隔断前面。
##   拆成「一行墙 = 一个条目」之后，玩家能和每一行墙各自比深度，
##   站在墙南边 → 玩家挡住墙；站在墙北边 → 墙挡住玩家。这才是俯视游戏的正确遮挡。

const FONT_SIZE := 9

const FrameData = preload("res://scripts/frame_data.gd")
const HouseShape = preload("res://scripts/house_shape.gd")
const AssetDraw = preload("res://scripts/asset_draw.gd")
## NPC 站位表（N2）：纯数据，只读 data/npc.json；画法在本文件 _draw_npc()。
const NpcData = preload("res://scripts/npc.gd")

## 伪 3D 抬升高度 = 一整格（house-spec §4.8.1 已定）。
## 写死在代码里，不进 frames.json、不进 houses_data.json：
## 1926→2026 是同几栋实体房子，高度不随时间变。给了逐帧字段，
## 迟早有人微调成「推时间时房子在呼吸」。
const EXTRUDE := 32.0

## 屋顶用色（必须和墙有好区分，§4.8.2 明确「屋顶要能一眼区分是屋顶」）。
const ROOF_COLOR := Color("#6b4b3e")        # 瓦面：偏褐红
const ROOF_RIDGE := Color("#8f6a56")        # 屋脊：亮一档
const ROOF_EAVE := Color("#4a342c")         # 檐边：暗一档
const TRUNK_COLOR := Color("#5a4433")       # 树干

## 屋顶让开的「北侧房檐带」（2026-11-26 用户反馈）。
## 原来只有「站在 wings 里」才不画屋顶，于是站在房子**北面**（含檐下、北院）时
## 抬头只有一片屋顶，室内家具完全看不见 —— 「进屋看家具」这条玩法从北侧不可达。
## 现在：wings 本身 + 其北沿往北 3 格、东西各 1 格，都算「要看进去」。
## 北侧 96px 是「人站到檐下」的实际距离（檐口只外扩 1px，站得到）；
## 东西各 32px 是为了沿墙擦身而过时屋顶别一格一格闪。
const ROOF_APRON_NORTH := 96.0
const ROOF_APRON_SIDE := 32.0

# 房子贴图缓存：id → {base, roof}（null = 没有图，只查一次；不每帧 load 刷 ERROR）
static var _tex_cache := {}

# polygon → 32px 平铺段缓存：`帧id|shape下标` → Array[Rect2]（世界坐标、格对齐）
var _poly_cache := {}

# NPC 站位按帧分桶：帧id → Array[Dictionary]（N2）。_ready() 里读一次，之后只读。
var _npcs_by_frame := {}

var frame: FrameData = null
var time_mode := false
var font: Font = ThemeDB.fallback_font

# 时间轴模式下世界整体的一种冷暖偏移，让五个年代第一眼就能分开
var year_tint := Color(1, 1, 1, 1)

## NPC 贴图常驻缓存：在 _draw() 里 load() 会让资源在命令提交后被释放 ⇒ 画成白块。
var _npc_tex_cache := {}

# 玩家世界坐标。用来判「玩家是不是站在这栋房子的 wings 里」→ 决定画不画屋顶。
# 每帧由 main.gd 通过 set_player_state() 灌进来；房间是逐帧数据，不缓存布尔（§4.8.4 陷阱）。
var player_pos := Vector2.ZERO

# 玩家节点（只当状态载体）。由 main.gd 通过 set_player_ref() 注入。
var player_ref: Node2D = null

# 玩家状态缓存 —— 只为了判「要不要重画」，避免每帧整页重绘。
var _p_facing := Vector2.ZERO
var _p_walking := false
var _p_walk_phase := 0.0
var _p_phasing := false
var _p_time := false


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	# 断崖大瓦用世界坐标 uv 平铺（见 _draw_cliff），所以必须开纹理重复；
	# 不开的话 uv>1 会被钳到边缘，整条崖面变成一根拉长的条纹。
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	# NPC 站位按帧分桶（N2 §4.3-②）：读一次就够，换年代不重读文件。
	_npcs_by_frame = {}
	for np in NpcData.load_all():
		var nfid := String(np["frame"])
		if not _npcs_by_frame.has(nfid):
			_npcs_by_frame[nfid] = []
		_npcs_by_frame[nfid].append(np)


func show_frame(f: FrameData, is_time: bool) -> void:
	frame = f
	time_mode = is_time
	queue_redraw()


func set_year_tint(c: Color) -> void:
	year_tint = c
	queue_redraw()


## 玩家位置变了才重画（每帧都在调，必须做等值判断，否则整页每帧重绘）。
func set_player_pos(p: Vector2) -> void:
	if p.is_equal_approx(player_pos):
		return
	player_pos = p
	queue_redraw()


## 玩家状态通路（排序需要的全套）：pos / facing / walking / walk_phase / phasing / time_mode。
## 任何一项变了才重画；走路时 walk_phase 一直在变 → 本来也会因为位置变而重绘，不额外花钱。
## phasing 在第 5 位（这个位置原本放撞墙后仰量）：虚化的半透明由 player.gd 自己按这个布尔算。
func set_player_state(p: Vector2, facing: Vector2, walking: bool, walk_phase: float,
		phasing: bool, is_time: bool) -> void:
	var changed := (not p.is_equal_approx(player_pos)) \
		or (not facing.is_equal_approx(_p_facing)) \
		or (walking != _p_walking) \
		or (not is_equal_approx(walk_phase, _p_walk_phase)) \
		or (phasing != _p_phasing) \
		or (is_time != _p_time)
	player_pos = p
	_p_facing = facing
	_p_walking = walking
	_p_walk_phase = walk_phase
	_p_phasing = phasing
	_p_time = is_time
	if player_ref != null:
		player_ref.set("phasing", phasing)
	if changed:
		queue_redraw()


## 注入玩家节点：它的像素由本节点在排序循环里画（player.gd 只剩状态）。
func set_player_ref(p: Node2D) -> void:
	player_ref = p
	if p != null:
		p.set("draw_target", self)
	queue_redraw()


func _draw() -> void:
	if frame == null:
		return

	# 地面：先铺整帧地面色（C4 容错 —— 贴图缺失时不能变成透明），再盖 32px 地面瓦片。
	# 瓦片**只在主通道画这一遍**，不进 _draw_scene 的三遍色差：
	# 满屏平铺的花纹每 32px 一个接缝，叠三遍 ±1px 会让每条接缝都长出红/青重影。
	draw_rect(Rect2(Vector2.ZERO, size), _grade(frame.ground), true)
	var gtex := AssetDraw.ground_tex(frame.id)
	if gtex != null:
		draw_texture_rect(gtex, Rect2(Vector2.ZERO, size), true,
			_grade(Color.WHITE) if time_mode else Color.WHITE)

	if not time_mode:
		_draw_scene(Vector2.ZERO, Color(1, 1, 1, 1), 1.0, false)
		return

	# 色差：红往左、青往右，各偏 1px，低透明度
	_draw_scene(Vector2(-1, 0), Color(1.0, 0.55, 0.55, 1.0), 0.45, true)
	_draw_scene(Vector2(1, 0), Color(0.55, 0.85, 1.0, 1.0), 0.45, true)
	_draw_scene(Vector2.ZERO, Color(1, 1, 1, 1), 1.0, true)

	_draw_vignette()


## 去饱和 + 年代染色
func _grade(c: Color) -> Color:
	if not time_mode:
		return c
	var l := c.get_luminance()
	var g := Color(l, l, l, c.a)
	return g.lerp(Color(l * year_tint.r, l * year_tint.g, l * year_tint.b, c.a), 0.5)


## 一遍场景 = 背景层 + 前景层（前景层内部按 sort_y 排）。
func _draw_scene(offset: Vector2, tint: Color, alpha_mul: float, grade: bool) -> void:
	_draw_back(offset, tint, alpha_mul, grade)
	_draw_front(offset, tint, alpha_mul, grade)


## 背景层：地面铺装 + 房子的 lot 底色/房间色块。固定顺序，不参与排序。
func _draw_back(offset: Vector2, tint: Color, alpha_mul: float, grade: bool) -> void:
	var sc := _scene_tex_color(tint, alpha_mul, grade)
	var shapes: Array = frame.shapes

	for si in shapes.size():
		var sd: Dictionary = shapes[si]
		var c: Color = Color(String(sd.get("color", "#888888")))
		if grade:
			c = _grade(c)
		c = Color(c.r * tint.r, c.g * tint.g, c.b * tint.b, c.a * alpha_mul)

		var label := String(sd.get("label", ""))
		var stype := String(sd.get("type", ""))

		if stype == "house":
			_draw_house_base(sd, offset, tint, alpha_mul, grade)
		elif stype == "circle":
			# 树/井是立着的物件 → 前景层排序
			pass
		elif stype == "rect":
			if _is_standing_rect(sd):
				pass
			elif bool(sd.get("road", false)):
				# 主路：32px 路面瓦片按**每个 rect** 平铺（C3 —— 不再整帧 bbox 贴一次整张路图）
				var rr: Array = sd.get("rect", [0, 0, 0, 0])
				var rrect := Rect2(float(rr[0]), float(rr[1]), float(rr[2]), float(rr[3]))
				var rtex := AssetDraw.road_tex(frame.id)
				if rtex != null:
					draw_texture_rect(rtex, Rect2(rrect.position + offset, rrect.size), true, sc)
				else:
					draw_rect(Rect2(rrect.position + offset, rrect.size), c, true)
			elif label == "坝":
				# 石坝：一张图对应一个 rect
				var r: Array = sd.get("rect", [0, 0, 0, 0])
				var rect := Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
				var dtex := AssetDraw.scene_tex(frame.id, "dam")
				if dtex != null:
					draw_texture_rect(dtex, Rect2(rect.position + offset, rect.size), false, sc)
				else:
					draw_rect(Rect2(rect.position + offset, rect.size), c, true)
			elif label == "院墙" or label == "院门":
				# v7 东街院子：院墙 1 格厚（40 格长的那种 rect 宽 > 1 格 ⇒ 不进
				# _is_standing_rect、也不该走 _draw_prop 的纯色块），在这里按
				# 32px 瓦片平铺 + 抬高 12px 的伪 3D 顶面/南立面画。
				_draw_yard_wall(sd, offset, tint, alpha_mul, grade)
			elif label != "":
				# 其余带 label 的 rect 是「立着的小件」→ 前景层（_draw_prop），地面层不画
				pass
			else:
				# 田块：32px 田瓦片按**每个 rect** 平铺。
				# 旧实现把全部无 label rect merge 成一个大 bbox 再贴整张田图
				# ⇒ 田块之间的空隙也被糊上田纹（A1 有 28 块田，合并后是一整片）。
				var fr: Array = sd.get("rect", [0, 0, 0, 0])
				var frect := Rect2(float(fr[0]), float(fr[1]), float(fr[2]), float(fr[3]))
				var ftex := AssetDraw.field_tex(frame.id)
				if ftex != null:
					draw_texture_rect(ftex, Rect2(frect.position + offset, frect.size), true, sc)
				else:
					draw_rect(Rect2(frect.position + offset, frect.size), c, true)
		elif stype == "path":
			var pts: Array = []
			for p in sd.get("points", []):
				var pa: Array = p
				pts.append(Vector2(float(pa[0]), float(pa[1])) + offset)
			if pts.size() >= 2:
				draw_polyline(pts, c, float(sd.get("width", 20)), true)
		elif stype == "polygon":
			# polygon 按 label 分派贴图（§3.2 事故核心）：
			#   河 → 水面瓦片；路（环道 / 竖车道）→ 路面瓦片；
			#   岛 / 山 → 美术还没交图，polygon_tex 回 null ⇒ 保留纯色降级（缺口登记在反馈文档）。
			# 平铺范围 = 「格心落在多边形内的 32px 格」，按行合并成段后 tile=true 贴，
			# 相位与逐格贴一致（像素相同），调用数从千级降到几十。
			# 绝不拿 bbox 近似 —— 环道的 bbox 比真实环大一圈，会糊到内岛上。
			var ptex := AssetDraw.polygon_tex(frame.id, label)
			if label == "崖":
				# 断崖走逐格：4 个岩面变体按格哈希轮转（把 32px 的平铺周期打散到 128px），
				# 每列最上面那一格换「崖顶草沿」瓦 —— 草沿 + 垂下的草根是"这里比村子高"的线索。
				_draw_cliff(_poly_rects(si, sd), offset, sc)
			elif ptex != null:
				for span in _poly_rects(si, sd):
					var sr: Rect2 = span
					draw_texture_rect(ptex, Rect2(sr.position + offset, sr.size), true, sc)
			else:
				var poly: PackedVector2Array = PackedVector2Array()
				for p in sd.get("points", []):
					var pa: Array = p
					poly.append(Vector2(float(pa[0]), float(pa[1])) + offset)
				if poly.size() >= 3:
					draw_colored_polygon(poly, c)


## 断崖：崖面用 1024×1024 无缝大瓦整段平铺（周期 32 格，一屏看不出重复），
## 每列最上一格叠崖顶草沿瓦，最下一格压接地影。
## 段已在 `_poly_rects` 里按行升序合并好，所以「某列第一次出现的行号」就是该列顶行。
func _draw_cliff(spans: Array, offset: Vector2, sc: Color) -> void:
	var tops := {}
	var bots := {}
	for span in spans:
		var sr: Rect2 = span
		var gy := int(round(sr.position.y / AssetDraw.TILE))
		var g0 := int(round(sr.position.x / AssetDraw.TILE))
		var g1 := int(round((sr.position.x + sr.size.x) / AssetDraw.TILE)) - 1
		for gx in range(g0, g1 + 1):
			if not tops.has(gx):
				tops[gx] = gy
			bots[gx] = gy
	var ymin := 99999
	var ymax := -99999
	for gx_t in tops.keys():
		ymin = mini(ymin, int(tops[gx_t]))
		ymax = maxi(ymax, int(bots[gx_t]))
	var span_h := maxi(1, ymax - ymin)
	# 4 张 512 变体按「512px 方块」轮换：单张大瓦只是把周期拉长，玩家贴着崖走
	# 几十步还是会撞上同一张；按方块换变体，任意相邻方块的图案都不同 = 没有周期。
	const BLOCK := 256.0
	for span_b in spans:
		var sb: Rect2 = span_b
		var gyb := int(round(sb.position.y / AssetDraw.TILE))
		var t := clampf(float(gyb - ymin) / float(span_h), 0.0, 1.0)
		var f := 0.94 - 0.30 * t
		var col := Color(sc.r * f, sc.g * f, sc.b * f, sc.a)
		# 用世界坐标当 uv + texture_repeat：贴图相位跟着地图走，
		# 不会因为"每段矩形各自从左上角开始铺"而在段与段之间出现竖缝。
		var by := int(floor(sb.position.y / BLOCK))
		var x := sb.position.x
		var xend := sb.position.x + sb.size.x
		while x < xend:
			var bx := int(floor(x / BLOCK))
			var nx := minf(xend, (float(bx) + 1.0) * BLOCK)
			var tex: Texture2D = AssetDraw.cliff_var((bx * 73856093) ^ (by * 19349663))
			if tex != null:
				var org := Vector2(float(bx) * BLOCK, float(by) * BLOCK)
				var q0 := Vector2(x, sb.position.y)
				var q1 := Vector2(nx, sb.position.y)
				var q2 := Vector2(nx, sb.position.y + sb.size.y)
				var q3 := Vector2(x, sb.position.y + sb.size.y)
				draw_polygon(PackedVector2Array([q0 + offset, q1 + offset, q2 + offset, q3 + offset]),
						PackedColorArray([col, col, col, col]),
						PackedVector2Array([(q0 - org) / BLOCK, (q1 - org) / BLOCK,
								(q2 - org) / BLOCK, (q3 - org) / BLOCK]),
						tex)
			x = nx
	for span in spans:
		var sr2: Rect2 = span
		var gy2 := int(round(sr2.position.y / AssetDraw.TILE))
		var h0 := int(round(sr2.position.x / AssetDraw.TILE))
		var h1 := int(round((sr2.position.x + sr2.size.x) / AssetDraw.TILE)) - 1
		for gx2 in range(h0, h1 + 1):
			if int(tops.get(gx2, -9999)) != gy2:
				continue
			var lip := AssetDraw.cliff_lip(gx2 * 5 + gy2)
			if lip == null:
				continue
			var ldst := Rect2(Vector2(gx2, gy2) * AssetDraw.TILE + offset,
					Vector2(AssetDraw.TILE, AssetDraw.TILE))
			draw_texture_rect(lip, ldst, false, sc)
	# 崖脚接地影：最下一格压一层半透明黑，否则整面崖"浮"在草地上
	for span in spans:
		var sr3: Rect2 = span
		var gy3 := int(round(sr3.position.y / AssetDraw.TILE))
		var k0 := int(round(sr3.position.x / AssetDraw.TILE))
		var k1 := int(round((sr3.position.x + sr3.size.x) / AssetDraw.TILE)) - 1
		for gx3 in range(k0, k1 + 1):
			if int(bots.get(gx3, -9999)) != gy3:
				continue
			var sdst := Rect2(Vector2(gx3, gy3) * AssetDraw.TILE + offset,
					Vector2(AssetDraw.TILE, AssetDraw.TILE))
			draw_rect(sdst, Color(0, 0, 0, 0.22))
	# 崖体投影 + 崖顶亮棱：让崖"凸起来"的两条关键线索。
	# 做法：把崖占的格建成集合，只在**暴露的边**上画（邻格不是崖）——
	# 逐格画一整块会把内部也糊黑，而按"列"判断在锯齿边缘会整段漏掉。
	var t := AssetDraw.TILE
	var cells := {}
	for span_c in spans:
		var rc: Rect2 = span_c
		var cy := int(round(rc.position.y / t))
		var cx0 := int(round(rc.position.x / t))
		var cx1 := int(round((rc.position.x + rc.size.x) / t)) - 1
		for cx in range(cx0, cx1 + 1):
			cells[Vector2i(cx, cy)] = true
	for key in cells.keys():
		var k: Vector2i = key
		var x0 := float(k.x) * t + offset.x
		var y0 := float(k.y) * t + offset.y
		# 顶棱：受光的 3px 亮线（崖顶草沿下面那道）
		if not cells.has(Vector2i(k.x, k.y - 1)):
			draw_rect(Rect2(Vector2(x0, y0), Vector2(t, 3.0)), Color(1, 1, 1, 0.13))
			# 北侧也是"玩家看到的那一面"：南方那道崖带，玩家站在北边面对它，
			# 只压亮棱会读成一块地贴；在崖的内侧压一条暗棱、外侧落一条影，
			# 才会有"墙立起来"的感觉。
			draw_rect(Rect2(Vector2(x0, y0 + 3.0), Vector2(t, 6.0)), Color(0, 0, 0, 0.28))
			draw_rect(Rect2(Vector2(x0, y0 - 2.0), Vector2(t, 3.0)), Color(0, 0, 0, 0.42))
			draw_rect(Rect2(Vector2(x0, y0 - 12.0), Vector2(t, 10.0)), Color(0, 0, 0, 0.22))
			draw_rect(Rect2(Vector2(x0, y0 - 22.0), Vector2(t, 10.0)), Color(0, 0, 0, 0.11))
		# 崖壁侧立面：暴露边**内侧**压暗一条，模拟岩壁朝下/侧背光的面。
		# 这一笔比外面的投影更关键 —— 没有它，崖就是一块贴在地上的色块。
		if not cells.has(Vector2i(k.x, k.y + 1)):
			draw_rect(Rect2(Vector2(x0, y0 + t - 4.0), Vector2(t, 4.0)), Color(0, 0, 0, 0.30))
			draw_rect(Rect2(Vector2(x0, y0 + t - 10.0), Vector2(t, 6.0)), Color(0, 0, 0, 0.16))
		if not cells.has(Vector2i(k.x + 1, k.y)):
			draw_rect(Rect2(Vector2(x0 + t - 4.0, y0), Vector2(4.0, t)), Color(0, 0, 0, 0.28))
			draw_rect(Rect2(Vector2(x0 + t - 10.0, y0), Vector2(6.0, t)), Color(0, 0, 0, 0.15))
		if not cells.has(Vector2i(k.x - 1, k.y)):
			draw_rect(Rect2(Vector2(x0, y0), Vector2(4.0, t)), Color(0, 0, 0, 0.28))
			draw_rect(Rect2(Vector2(x0 + 4.0, y0), Vector2(6.0, t)), Color(0, 0, 0, 0.15))
		# 南侧落地投影：玩家最常走到这一侧，三段递减
		if not cells.has(Vector2i(k.x, k.y + 1)):
			draw_rect(Rect2(Vector2(x0, y0 + t), Vector2(t, 6.0)), Color(0, 0, 0, 0.26))
			draw_rect(Rect2(Vector2(x0, y0 + t + 6.0), Vector2(t, 6.0)), Color(0, 0, 0, 0.18))
			draw_rect(Rect2(Vector2(x0, y0 + t + 12.0), Vector2(t, 8.0)), Color(0, 0, 0, 0.10))
		# 东西两侧落地投影
		if not cells.has(Vector2i(k.x + 1, k.y)):
			draw_rect(Rect2(Vector2(x0 + t, y0), Vector2(6.0, t)), Color(0, 0, 0, 0.22))
			draw_rect(Rect2(Vector2(x0 + t + 6.0, y0), Vector2(6.0, t)), Color(0, 0, 0, 0.13))
		if not cells.has(Vector2i(k.x - 1, k.y)):
			draw_rect(Rect2(Vector2(x0 - 6.0, y0), Vector2(6.0, t)), Color(0, 0, 0, 0.22))
			draw_rect(Rect2(Vector2(x0 - 12.0, y0), Vector2(6.0, t)), Color(0, 0, 0, 0.13))


## polygon → 32px 格平铺段（缓存，世界坐标、格对齐）。
## 段 = 同一行里连着的「格心在多边形内」的格子合并而成；tile=true 的相位与逐格贴相同。
func _poly_rects(idx: int, sd: Dictionary) -> Array:
	var key := "%s|%d" % [frame.id, idx]
	if _poly_cache.has(key):
		return _poly_cache[key]
	var poly := PackedVector2Array()
	for p in sd.get("points", []):
		var pa: Array = p
		poly.append(Vector2(float(pa[0]), float(pa[1])))
	var rects := AssetDraw.poly_tile_rects(poly, AssetDraw.TILE)
	_poly_cache[key] = rects
	return rects


## 贴图用的调制色：普通帧白，时间轴模式下去饱和 + 年代染色 + 色差叠加。
func _scene_tex_color(tint: Color, alpha_mul: float, grade: bool) -> Color:
	var tc := Color.WHITE
	if grade:
		tc = _grade(tc)
	return Color(tc.r * tint.r, tc.g * tint.g, tc.b * tint.b, alpha_mul)


## 这个 rect 是不是「立着的物件」（该参与 y-sort）。
## 规则：solid 且占地小（宽 ≤ 一格、高 ≤ 两格）→ 立着（这一类小件）。
## 地面铺装（road:true 的路、田块、坝）→ 不参与排序，永远在背景层。
func _is_standing_rect(sd: Dictionary) -> bool:
	if bool(sd.get("road", false)):
		return false
	if not bool(sd.get("solid", false)):
		return false
	var r: Array = sd.get("rect", [0, 0, 0, 0])
	return float(r[2]) <= HouseShape.TILE and float(r[3]) <= HouseShape.TILE * 2.0


## 前景层：收集可排序物件 → 按 sort_y（底边）排 → 依次画。
## 玩家是其中一条（不再是独立的 z_index=10 节点）。
##
## §2.3「井永远可见 + 永不挡玩家」的做法 = **就地补画（overlay）**，不是重排：
##   第一遍：照常按 sort_y 画全部（顺序一点没动）；
##   补画 A：某棵树画在井之后、而且树冠真的压住那口井 → 紧跟在这棵树之后
##            把那口井再画一遍（井口永远看得见）；
##   补画 B：某口井真的盖住了玩家 → 紧跟在这口井（它的**最后一次**画）之后
##            把玩家再画一遍（井永远不挡人）。
## 为什么不用「把井从排序链里摘出来另开一层」：
##   那会打乱 sort_y 的单调性（_mdtest/sort_check.gd:250 / _mdtest/asset_draw_check.gd:287
##   断言前景层 sort_y 有序），也会改掉井与墙/家具的相对关系。
## 为什么补画要「就地」而不是「画在整层最后」：
##   画在最后 = 井会盖住它南边的墙/屋顶/家具，玩家会盖住南边的墙 ——
##   那正是 §2.3 要守住的「不破坏墙/屋顶/家具/门洞/standing rect 前后关系」。
##   就地补画只把「真重叠的那一对」往后挪一格，其余相对关系一动不动：
##     · 井被补画到树之后 ⇒ 树冠不再压住井口；
##     · 井的南边那些东西（sort_y 更大）仍然画在井之上 ⇒ 井与墙/家具的关系没变。
func _draw_front(offset: Vector2, tint: Color, alpha_mul: float, grade: bool) -> void:
	var ents := _collect_front()
	var n := ents.size()
	# ---- 分类：1 = 贴地地标（井），2 = 立着的树，其他 = 0 ----
	var kinds: Array = []
	for i in n:
		kinds.append(_prop_kind(ents[i]))
	# ---- 哪口井被哪些「画在它后面」的树压住（屏幕上真的重叠才算）----
	var coverers: Array = []
	for i in n:
		coverers.append([])
	for i in n:
		if int(kinds[i]) != 1:
			continue
		for j in range(i + 1, n):
			if int(kinds[j]) != 2:
				continue
			if _circle_bounds(ents[i]["sd"]).intersects(_circle_bounds(ents[j]["sd"])):
				(coverers[i] as Array).append(j)

	for i in n:
		_draw_entry(ents[i], offset, tint, alpha_mul, grade)
		var k := int(kinds[i])
		if k == 2:
			# ---- 补画 A：这棵树盖住的井，画到树冠之上 ----
			for w in n:
				if not (coverers[w] as Array).has(i):
					continue
				_draw_entry(ents[w], offset, tint, alpha_mul, grade)
				# ---- 补画 B：玩家在这口井之上 ----
				if _player_over_well(ents[w]["sd"]):
					_draw_player(offset)
		elif k == 1 and (coverers[i] as Array).is_empty():
			# ---- 补画 B：这口井没被树压住，但它盖住了玩家 ----
			if _player_over_well(ents[i]["sd"]):
				_draw_player(offset)


## 前景层条目属于哪一类（0 = 其他 / 1 = 贴地地标 / 2 = 立着的树）。
func _prop_kind(e: Dictionary) -> int:
	if String(e.get("kind", "")) != "prop":
		return 0
	var sd: Dictionary = e["sd"]
	if String(sd.get("type", "")) != "circle":
		return 0
	var label := String(sd.get("label", ""))
	var rad := float(sd.get("radius", 4))
	if _is_ground_landmark(label):
		return 1
	if _is_standing_tree(label, rad):
		return 2
	return 0


## 玩家被这口井盖住了吗？（PROMPT-render-fix-exec §2.3 ②）
## 判据 = 玩家的身体框和井的外接盒真的相交 —— 只在「真挡住」时才补画玩家，
## 免得把井南边的玩家提到墙前面去。
func _player_over_well(sd: Dictionary) -> bool:
	if player_ref == null:
		return false
	# 主角精灵 32×64，脚底对齐 position.y + RADIUS ⇒ 身体框 = 上探 50px
	var body := Rect2(player_pos.x - 16.0, player_pos.y - 50.0, 32.0, 64.0)
	return _circle_bounds(sd).intersects(body)


## 把玩家画一次（补画用；与 _draw_entry 的 "player" 分支同一条路径）。
func _draw_player(offset: Vector2) -> void:
	var p := player_ref
	if p != null and p.has_method("draw_self"):
		p.call("draw_self", offset)


## 画一条前景层条目（墙体/门洞/屋顶/家具/树井/玩家）。
func _draw_entry(e: Dictionary, offset: Vector2, tint: Color,
		alpha_mul: float, grade: bool) -> void:
	match String(e["kind"]):
		"walls":
			var sid := String(e["sid"])
			# 美术 base 图里已经画好了墙顶面 + 南立面（_gen_shells.py 的
			# draw_cap / draw_facade）—— 再叠一层引擎色块就是「双份墙」。
			# 有图 ⇒ 不画色块，但 **L9 修复**：base 图整体在背景层，永远不会挡人，
			# 玩家站在墙北/墙内南墙前会「画在墙之上」（＝ 玩家报的「人站在墙上」，
			# 只在 A1–A3 美术路径出现）。所以这里把 base 图里**该墙行那一条**按原
			# 位置补贴回前景层：像素与背景完全相同 ⇒ 画面无缝，只换来正确深度。
			if _art_walls(sid):
				_draw_art_wall_strips(String(e["sid"]), e["cells"],
					e["hpos"], offset, tint, alpha_mul, grade)
				return
			var wall_col := _shade(HouseShape.WALL_COLOR, tint, alpha_mul, grade)
			var top_col := _shade(HouseShape.WALL_TOP, tint, alpha_mul, grade)
			_draw_walls_row(e["cells"], offset, wall_col, top_col, true)
		"door":
			var sid2 := String(e.get("sid", ""))
			# 同上：门 / 院门也在 base 图里（draw_door / draw_gate）。
			if _art_walls(sid2):
				return
			var dd: Dictionary = e["d"]
			var dc: Color = HouseShape.GATE_COLOR if bool(dd["gate"]) else HouseShape.DOOR_COLOR
			var dr: Rect2 = dd["rect"]
			draw_rect(Rect2(dr.position + offset, dr.size),
				_shade(dc, tint, alpha_mul, grade), true)
		"roof":
			_draw_roof(e["data"], e["hpos"], offset, tint, alpha_mul, grade,
				_house_tex(String(e["sid"]))["roof"])
		"furniture":
			_draw_furniture(e["f"], offset, tint, alpha_mul, grade)
		"prop":
			_draw_prop(e["sd"], offset, tint, alpha_mul, grade)
		"player":
			var p := player_ref
			if p != null and p.has_method("draw_self"):
				p.call("draw_self", offset)
		"npc":
			_draw_npc(e["npc"], offset, tint, alpha_mul, grade)


## 收集前景层条目并排序。
## 排序键统一 = 精灵底边（脚那条线）：
##   玩家   position.y + RADIUS * 0.7
##   树     树冠底缘 center.y + radius（§2.1 之后树冠不再上抬 ⇒ 冠心 = 圆心）
##   井     圆盘底缘 center.y + radius
##   家具   占地 rect 的底边 rect.end.y
##   墙     该行格子的南沿
##   门     该行格子的北沿（L9 改，原为南沿）—— 见下面 "door" 分支注释
##   屋顶   wings 南沿
## seq 是「同深度时的稳定序」：sort_custom 不保证稳定，必须自己带一个全序字段。
##
## ⚠ 排序链**只加不减**：§2.3 的「井恒可见 + 不挡玩家」用**补画**实现
##   （_draw_front() 的补画 A / 补画 B），**不动这里的 sort_y** ——
##   排序链一改，_mdtest/sort_check.gd:250 和 _mdtest/asset_draw_check.gd:287
##   的「sort_y 单调」断言就会红，墙/家具与玩家的相对关系也会漂。
func _collect_front() -> Array:
	var ents: Array = []
	for s in frame.shapes:
		var sd: Dictionary = s
		match String(sd.get("type", "")):
			"house":
				var sid := String(sd.get("id", ""))
				var sp: Array = sd.get("pos", [0, 0])
				var hpos := Vector2(float(sp[0]), float(sp[1]))
				var data := HouseShape.house(sid)
				if data.is_empty():
					continue
				# ---- 墙：按行拆成多个排序条目（每行墙格子的南沿 = 那一行的脚线）----
				var rows := {}
				for c in HouseShape.wall_render_cells(data, hpos):
					var cd: Dictionary = c
					var rr: Rect2 = cd["rect"]
					var ry := int(round((rr.position.y - hpos.y) / HouseShape.TILE))
					if not rows.has(ry):
						rows[ry] = []
					rows[ry].append(cd)
				for ry in rows.keys():
					ents.append({
						"kind": "walls", "sid": sid, "cells": rows[ry], "hpos": hpos,
						"sort_y": hpos.y + (float(int(ry)) + 1.0) * HouseShape.TILE,
						"seq": ents.size(),
					})
				# ---- 门洞：地面层的开口 ----
				# L9 修复「人出现在门下面」+「门色块压在墙顶面上」（§0.2 坑4 / §2.3-b）：
				#   旧键 = 格南沿 = 同排墙的键，门靠 seq 后 append ⇒ 门色块盖墙顶；
				#   玩家站门格中心时脚线 = 南沿 − 6.2 ⇒ 门永远排在玩家之后、把玩家糊住。
				#   新键 = 格北沿（门在墙线上，比玩家入门格的脚线小）：
				#     ① 玩家进任意门格（脚线进格）→ 脚线 > 门键 → 人画在门之上；
				#     ② 同排墙键 = 南沿 > 门键 → 墙后画，但墙只占自己的格、横向不压门；
				#     ③ 玩家退到门外北（脚线 < 北沿）→ 门挡住人（门槛在墙线，合理）。
				#   碰撞不动（solid_rects 仍不含门格）⇒ DOOR_PASSABLE 不变。
				for d in HouseShape.door_rects(data, hpos):
					var dd: Dictionary = d
					var dr: Rect2 = dd["rect"]
					var dry := int(round((dr.position.y - hpos.y) / HouseShape.TILE))
					ents.append({
						"kind": "door", "d": dd, "sid": sid,
						"sort_y": hpos.y + float(dry) * HouseShape.TILE,
						"seq": ents.size(),
					})
				# ---- 屋顶：整栋一块，深度 = wings 南沿（玩家进屋就不画）----
				ents.append({
					"kind": "roof", "sid": sid, "data": data, "hpos": hpos,
					"sort_y": _roof_sort_y(data, hpos), "seq": ents.size(),
				})
				# ---- 家具：独立物件，和玩家一起排序，才能「绕到桌后被挡」----
				for f in HouseShape.furniture_rects(data, hpos):
					var fr: Rect2 = f["rect"]
					ents.append({
						"kind": "furniture", "f": f,
						"sort_y": fr.end.y, "seq": ents.size(),
					})
			"circle":
				var cp: Array = sd.get("center", [0, 0])
				var rad := float(sd.get("radius", 4))
				ents.append({
					"kind": "prop", "sd": sd,
					"sort_y": _circle_sort_y(sd), "seq": ents.size(),
				})
			"rect":
				if _is_standing_rect(sd):
					var r: Array = sd.get("rect", [0, 0, 0, 0])
					var rect := Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
					ents.append({
						"kind": "prop", "sd": sd,
						"sort_y": rect.end.y, "seq": ents.size(),
					})

	# 玩家也进排序链（脚线 = position.y + RADIUS * 0.7）
	if player_ref != null:
		ents.append({
			"kind": "player",
			"sort_y": player_pos.y + 14.0 * 0.7, "seq": ents.size(),
		})

	# NPC 进同一条排序链（N2 §4.3-③），键和玩家**同一个表达**：
	# 玩家的 pos 是身体中心（身体框 :389 = Rect2(pos.x-16, pos.y-18, 32, 32)），脚底 = pos.y + 14，
	# 所以玩家的键在脚线上方 4.2px；NPC 的 pos 本身就是脚底 ⇒ 要减掉那 14px 才和玩家同口径，
	# 否则 NPC 会在同一条脚线上恒定压住玩家（v1 的 bug，差 14px = 0.44 格）。
	# ⚠ 不许多加偏移：:451 的红线就是「所有条目共用一个脚线口径」。
	if frame != null:
		for np in _npcs_by_frame.get(frame.id, []):
			var np_p: Vector2 = np["pos"]
			ents.append({
				"kind": "npc", "npc": np,
				"sort_y": np_p.y + 14.0 * 0.7 - 14.0, "seq": ents.size(),
			})

	ents.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var ay := float(a["sort_y"])
		var by := float(b["sort_y"])
		if not is_equal_approx(ay, by):
			return ay < by
		return int(a["seq"]) < int(b["seq"]))
	return ents


## 美术 base 图路径的墙遮挡补贴（L9 修复「人站在墙上」）。
## base 图（含墙顶面 + 南立面）整张画在**背景层**，前景 "walls" 条目又直接 return，
## 于是墙永远挡不住人 —— 玩家站墙北/墙内会「画在墙的抬高顶面上面」（玩家实机所见）。
## 修法：把 base 图里**该墙行那一横条**按原屏幕位置重贴回前景层。
##   · 贴的是同一张图、同一个落点 ⇒ 无遮挡时像素与背景逐点相同，画面零差异；
##   · 只是让墙行拿到它在排序链里的正常位置 ⇒ 墙北的玩家被墙盖住（正确遮挡）。
## 生成器（_gen_shells.py:482）对**每格墙**都画满 32px cap（不做引擎的 32/16 分类），
## 一格墙的抬高投影带 = 画布 [(gy−Y0)·32, +64]，屏幕带 = [body顶 − 32, body顶 + 32]。
## 逐格贴 64 高，横向相邻格会重叠贴同一批像素 ⇒ 无害。按行连续 x 合并省 draw call。
## 画布锚点：贴图左上落在 (hpos.x, hpos.y − EXTRUDE)，画布 (cx,cy) → 屏幕 (hpos.x+cx, hpos.y−EXTRUDE+cy)。
func _draw_art_wall_strips(sid: String, cells: Array, hpos: Vector2,
		offset: Vector2, tint: Color, alpha_mul: float, grade: bool) -> void:
	var tex: Texture2D = _house_tex(sid)["base"]
	if tex == null or cells.is_empty():
		return
	# 只在**全不透明的主通道**贴（alpha_mul = 1.0）：时间轴模式会先叠两层 alpha 0.45 的
	# 色差通道再画主通道，若在那两层也补贴，墙带就被合成 4 次、比别处更实 ⇒ 出现亮带。
	# 主通道里「不透明像素覆盖同一批不透明像素」= 逐点相同 ⇒ 画面零差异。
	if not is_equal_approx(alpha_mul, 1.0):
		return
	var data := HouseShape.house(sid)
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var x0 := int(lot[0])
	var y0 := int(lot[1])
	var tc := _scene_tex_color(tint, alpha_mul, grade)
	# cells 属同一行（_collect_front 已按行拆分）；按 x 合并连续段。
	var xs: Array = []
	for c in cells:
		xs.append(int((c as Dictionary)["cell"].x))
	xs.sort()
	var i := 0
	while i < xs.size():
		var start := int(xs[i])
		var j := i + 1
		while j < xs.size() and int(xs[j]) == start + (j - i):
			j += 1
		var ox := start - x0
		var oy := int((cells[0] as Dictionary)["cell"].y) - y0
		var w := j - i
		# dst 用与 _draw_house_base 完全相同的落点公式 (hpos.x+cx, hpos.y−EXTRUDE+cy)：
		# 重贴的像素 = 背景那一段墙（cap + facade，生成器画满 64 高），逐点相同。
		var src := Rect2(float(ox) * HouseShape.TILE, float(oy) * HouseShape.TILE,
			float(w) * HouseShape.TILE, HouseShape.TILE * 2.0)
		var dst := Rect2(Vector2(hpos.x + float(ox) * HouseShape.TILE,
			hpos.y + float(oy) * HouseShape.TILE - EXTRUDE) + offset,
			Vector2(float(w) * HouseShape.TILE, HouseShape.TILE * 2.0))
		draw_texture_rect_region(tex, dst, src, tc)
		i = j


## 屋顶的排序键 = wings 的南沿（屋体「站」着的那条线）。
static func _roof_sort_y(data: Dictionary, hpos: Vector2) -> float:
	var bottom := hpos.y
	for w in data.get("wings", []):
		var ww: Array = w
		bottom = maxf(bottom, hpos.y + (float(ww[1]) + float(ww[3])) * HouseShape.TILE)
	return bottom


## 圆的深度键 = 它**贴地的那条底边**（PROMPT-render-fix-exec §2.2）。
## 以前一律 center.y + radius * 0.7（一刀切），把「立着的树」和「贴地的井」混成一种。
## 现在按语义分开：
##   立着的（树，label 含「槐」）= 树冠底缘。§2.1 之后树冠不再上抬 ⇒ 冠心 = 圆心
##                              ⇒ 冠底缘 = center.y + radius。
##   贴地的（井/水塘等地面圆盘） = 圆盘底缘 = center.y + radius。
## 两者数值相同，但取值理由不同 —— 万一以后树冠恢复上抬，这里只要改「立着」那一支。
static func _circle_sort_y(sd: Dictionary) -> float:
	var cp: Array = sd.get("center", [0, 0])
	var rad := float(sd.get("radius", 4))
	var label := String(sd.get("label", ""))
	var center_y := float(cp[1])
	if _is_standing_tree(label, rad):
		# 立着的树：树冠底缘（§2.1 后树冠不抬 ⇒ 冠心 = 圆心）
		return center_y + rad
	# 贴地圆盘：圆盘底缘
	return center_y + rad


## 这个圆是不是「立着的树」？（label 含「槐」且够大 —— 小的色块是地面小圆盘）
static func _is_standing_tree(label: String, rad: float) -> bool:
	return label.find("槐") >= 0 and rad >= 12.0


## 这个圆是不是「贴地的小地标」？（井 / 水塘 / 地面圆盘 —— 标签含「井」等）
static func _is_ground_landmark(label: String) -> bool:
	return label.find("井") >= 0


## 圆的实际外接盒（贴图分支：按半径居中的方框；色块分支：圆本身）。
static func _circle_bounds(sd: Dictionary) -> Rect2:
	var cp: Array = sd.get("center", [0, 0])
	var rad := float(sd.get("radius", 4))
	var label := String(sd.get("label", ""))
	var center := Vector2(float(cp[0]), float(cp[1]))
	if _is_standing_tree(label, rad):
		# 色块树：树干在圆心下方一点，整体外接盒 = 冠（圆）∪ 树干
		var trunk := Rect2(center + Vector2(-2.0, rad * 0.22), Vector2(4.0, rad * 0.85))
		var crown := Rect2(center - Vector2(rad, rad), Vector2(rad * 2.0, rad * 2.0))
		return crown.merge(trunk)
	return Rect2(center - Vector2(rad, rad), Vector2(rad * 2.0, rad * 2.0))


## 房子 id → (族, 帧)，与 _ref/houses/gen_asset_breakdown.py 的 FAMILY 表一致。
## 美术交付路径是 assets/village/houses/<族>/<帧>_base.png 和 _roof.png（house-spec §4.8.5）。
const FAMILY := {
	"lu_house": ["lu", "a1"], "lu_a2": ["lu", "a2"], "lu_a3": ["lu", "a3"],
	"shen_a1": ["shen", "a1"], "shen_a2": ["shen", "a2"], "shen_a3": ["shen", "a3"],
	"mill_a1": ["mill", "a1"], "mill_a2": ["mill", "a2"], "mill_a3": ["mill", "a3"],
	"zhou_house": ["zhou", "a1"], "zhou_a2": ["zhou", "a2"], "zhou_a3": ["zhou", "a3"],
	# A4/A5：图还没到（`assets/village/houses/<族>/a4_base.png` 等尚不存在）⇒ 这里只是
	# **接线通路**：登记好族名+帧，美术 PNG 一落进对应目录就自动接管墙/门，引擎一个字不用改。
	# 缺图时 `_house_tex` 的 `ResourceLoader.exists` 判空 ⇒ 走引擎色块降级（不刷 ERROR）。
	# ⚠️ `market` 在 A4/A5 是同一条数据 id ⇒ 只能挂一套图；A5 若要独立一套，得数据侧拆 id。
	"market": ["market", "a4"],
	"shen_a4": ["shen", "a4"], "zhou_a4": ["zhou", "a4"], "zheng_a4": ["zheng", "a4"],
	"shen_a5": ["shen", "a5"], "toyshop": ["toyshop", "a5"], "school": ["school", "a5"],
}


## 这栋房子的墙/门**是否由美术 base 图接管**（引擎不再画色块）。
## base 图里已经画好了墙顶面 + 南立面 + 门窗 + 院门
## （_ref/art/gen/_gen_shells.py 的 draw_cap / draw_facade / draw_door / draw_gate），
## 再叠一层引擎色块就是「双份墙」。缺图才回引擎色块（降级路径永久保留）。
static func _art_walls(sid: String) -> bool:
	return _house_tex(sid)["base"] != null


## 取房子贴图（缓存；不存在只查一次，避免每帧 load 刷 ERROR）。
## 返回 {"base": Texture2D|null, "roof": Texture2D|null}。
## ⚠️ 缺图回色块的降级路径**永久保留**（DECIDE D8）——美术分批交付期间游戏始终可跑。
static func _house_tex(sid: String) -> Dictionary:
	if _tex_cache.has(sid):
		return _tex_cache[sid]
	var out := {"base": null, "roof": null}
	var fam: Array = FAMILY.get(sid, [])
	if fam.size() == 2:
		var dir := "res://assets/village/houses/%s/" % fam[0]
		for key in ["base", "roof"]:
			var path: String = dir + String(fam[1]) + "_" + key + ".png"
			if ResourceLoader.exists(path):
				out[key] = load(path) as Texture2D
	_tex_cache[sid] = out
	return out


## 房子的背景部分：lot 底色（院子 + 地面）+ 房间色块。固定在背景层，不参与排序。
##
## 美术 base 图（D6）：画布 = lot_w×32 × (lot_h+1)×32，**左上角锚点**贴到
## 世界 (lot_x, lot_y − 32)（顶部多出的那一格 = 墙立起来的高度）。
## 有图时贴图替代第 1/2 层色块；**别让 base 盖住第 3 层墙**（墙在前景层画）。
func _draw_house_base(sd: Dictionary, offset: Vector2, tint: Color,
		alpha_mul: float, grade: bool) -> void:
	var sid := String(sd.get("id", ""))
	var sp: Array = sd.get("pos", [0, 0])
	var hpos := Vector2(float(sp[0]), float(sp[1]))
	var data := HouseShape.house(sid)
	if data.is_empty():
		return

	var lot := HouseShape.lot_rect(data, hpos)
	var tex_base: Texture2D = _house_tex(sid)["base"]

	if tex_base != null:
		# 有美术底图：整张贴上去（顶部多出的一格是墙顶面/墙高）
		var tc := _scene_tex_color(tint, alpha_mul, grade)
		draw_texture_rect(tex_base,
			Rect2(Vector2(hpos.x, hpos.y - EXTRUDE) + offset,
				Vector2(lot.size.x, lot.size.y + EXTRUDE)), false, tc)
		if offset == Vector2.ZERO:
			_draw_label(sid, lot.position + Vector2(2, 12), HouseShape.LOT_OUTLINE)
		return

	# ---- 第 1 层：lot 底色（院子 + 地面，可走）----
	draw_rect(Rect2(lot.position + offset, lot.size),
		_shade(HouseShape.YARD_COLOR, tint, alpha_mul, grade), true)
	draw_rect(Rect2(lot.position + offset, lot.size),
		_shade(HouseShape.LOT_OUTLINE, tint, alpha_mul, grade), false, 2.0)
	if offset == Vector2.ZERO:
		_draw_label(sid, lot.position + Vector2(2, 12), HouseShape.LOT_OUTLINE)

	# ---- 第 2 层：房间色块 ----
	for room in HouseShape.room_rects(data, hpos):
		var rc: Color = HouseShape.ROOM_COLORS.get(String(room["color_key"]), Color("#6b5842"))
		draw_rect(Rect2(room["rect"].position + offset, room["rect"].size),
			_shade(rc, tint, alpha_mul, grade), true)


## 家具占位块 + 名字（可检视线索用橙框）。家具是独立排序条目，所以单独画。
##
## 美术 props 图（D6 底部中心锚点）：源图画布 = 占地宽×32 × (占地高×32 + 32)，
## 多出的那一格在**顶部**，底边 = 占地底边。
## 美术只是外观 —— 占地/线索/碰撞仍读 houses_data.json，贴图不决定尺寸。
## 匹配不到（学校施工类词 manifest 没有）→ 回色块，**不报错**。
func _draw_furniture(f: Dictionary, offset: Vector2, tint: Color,
		alpha_mul: float, grade: bool) -> void:
	var fr: Rect2 = f["rect"]
	var fc := HouseShape.FURN_COLOR if not f["clue"] else HouseShape.CLUE_COLOR

	var pd := AssetDraw.prop_draw(String(f["name"]), fr)
	if not pd.is_empty():
		var tc := _scene_tex_color(tint, alpha_mul, grade)
		draw_texture_rect(pd["tex"], Rect2((pd["dst"] as Rect2).position + offset,
			(pd["dst"] as Rect2).size), false, tc)
		# 线索家具仍画橙框（可检视提示不能丢）
		if bool(f["clue"]):
			draw_rect(Rect2(fr.position + offset, fr.size),
				_shade(HouseShape.CLUE_COLOR, tint, alpha_mul, grade), false, 1.0)
	else:
		draw_rect(Rect2(fr.position + offset, fr.size),
			_shade(fc, tint, alpha_mul, grade), true)

	if offset == Vector2.ZERO:
		_draw_label(String(f["name"]),
			fr.position + offset + Vector2(2, 10), HouseShape.WALL_COLOR)


## 立着的圆物件：树（加树干、树冠抬升）或井/水塘（平画）。
##
## 美术 scene 小件：老井 / 老槐 各有一张图，贴图**按半径居中**、
## 底边对齐圆的底边（和现有色块占位同一位置，占位大小不变）。
## 缺图 → 回原来的色块画法。
func _draw_prop(sd: Dictionary, offset: Vector2, tint: Color,
		alpha_mul: float, grade: bool) -> void:
	var stype := String(sd.get("type", ""))
	var label := String(sd.get("label", ""))
	var c: Color = Color(String(sd.get("color", "#888888")))
	if grade:
		c = _grade(c)
	c = Color(c.r * tint.r, c.g * tint.g, c.b * tint.b, c.a * alpha_mul)

	if stype == "circle":
		var cp: Array = sd.get("center", [0, 0])
		var center := Vector2(float(cp[0]), float(cp[1]))
		var rad := float(sd.get("radius", 4))
		var tex := _prop_tex(frame.id, label, rad)
		if tex != null:
			var tc := _scene_tex_color(tint, alpha_mul, grade)
			var box := _prop_box(center, rad, tex)
			draw_texture_rect(tex, Rect2(box.position + offset, box.size), false, tc)
			if label != "" and offset == Vector2.ZERO:
				_draw_label(label, center + offset + Vector2(rad + 3, 3), c)
			return
		# 树：label 含「槐」才加树干（老井也是 circle，label 是「老井·XX」，别误加）
		var is_tree := label.find("槐") >= 0
		if is_tree and rad >= 12.0:
			# 树干（先画，树冠压在上面）
			draw_rect(Rect2(center + offset + Vector2(-2, rad * 0.22),
				Vector2(4, rad * 0.85)), _shade(TRUNK_COLOR, tint, alpha_mul, grade))
			# 树冠**不再上抬**（PROMPT-render-fix-exec §2.1）。
			# 贴图分支（A1–A3）本来就不抬，色块上抬是历史补偿：结果 A4/A5 的树
			# 比贴图版高一截、还更靠前，正好把旁边的老井盖死（遮挡率 A4 61.8% / A5 100%）。
			# 现在色块冠心 = 圆心，和贴图版一致。
			draw_circle(center + offset, rad, c)
			# 树冠亮部（左上受光，house-spec §1 光从左上来）
			draw_circle(center + offset + Vector2(-rad * 0.25, -rad * 0.25), rad * 0.55,
				Color(c.r * 1.18, c.g * 1.18, c.b * 1.18, c.a))
		else:
			draw_circle(center + offset, rad, c)
		if label != "" and offset == Vector2.ZERO:
			_draw_label(label, center + offset + Vector2(rad + 3, 3), c)
	else:
		var r: Array = sd.get("rect", [0, 0, 0, 0])
		var rect := Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
		var tex := _prop_tex(frame.id, label, 0.0)
		if tex != null:
			var tc := _scene_tex_color(tint, alpha_mul, grade)
			draw_texture_rect(tex, Rect2(rect.position + offset, rect.size), false, tc)
		else:
			draw_rect(Rect2(rect.position + offset, rect.size), c, true)
		if label != "" and offset == Vector2.ZERO:
			_draw_label(label, rect.position + offset + Vector2(3, 10), c)


## v7 东街院子：院墙 / 院门（`label:"院墙"` / `label:"院门"`，1 格厚，solid:true）。
## 画法与 `_draw_walls_row` 同一套「纯垂直抬升」：
##   顶面 = 整块 rect 抬高 RAISE 后按 32px 瓦平铺；南立面 = rect 最南 RAISE 像素压暗。
## 为什么墙只抬 12px：玩家半径 14 > 12 ⇒ 贴墙走时脚线永远落在墙顶之上，
## 不会出现 house 那条「人站在墙上」的 L9 问题，所以院墙可以放心留在背景层
## （不必像房子那样把墙行补贴回前景层排序）。
## 院墙 rect 一律宽 > 1 格或高 > 2 格 ⇒ `_is_standing_rect()` 为假 ⇒ 不会被
## `_collect_front()` 收进排序链、也不会走 `_draw_prop()` 的纯色块分支。
func _draw_yard_wall(sd: Dictionary, offset: Vector2, tint: Color,
		alpha_mul: float, grade: bool) -> void:
	const RAISE := 12.0
	var r: Array = sd.get("rect", [0, 0, 0, 0])
	var rect := Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
	if rect.size.x <= 0.0 or rect.size.y <= 0.0:
		return
	var cap := Rect2(rect.position + offset + Vector2(0.0, -RAISE), rect.size)
	var face := Rect2(rect.position + offset + Vector2(0.0, rect.size.y - RAISE),
		Vector2(rect.size.x, RAISE))
	var tc := _scene_tex_color(tint, alpha_mul, grade)
	if String(sd.get("label", "")) == "院门":
		_draw_yard_gate(cap, face, tc, grade)
		return
	var tex := AssetDraw.scene_tex(frame.id, "wall_courtyard")
	if tex != null:
		draw_texture_rect(tex, cap, true, tc)
		# 南立面：**同一张瓦压暗**再平铺。第一版这里画的是纯色矩形，tc 在白帧下
		# 就是 #9e9e9e 的一条灰带，远看像地上掉了块水泥板（见 v7 反馈"最丑三处"）。
		draw_texture_rect(tex, face, true, _mulc(tc, 0.55))
		draw_rect(Rect2(face.position + Vector2(0.0, face.size.y - 1.0),
			Vector2(face.size.x, 1.0)), _mulc(tc, 0.42), true)
		# 墙顶沿一条 2px 亮线：远看才有「这道墙有厚度」的第一眼线索
		draw_rect(Rect2(cap.position, Vector2(cap.size.x, 2.0)), _mulc(tc, 1.10), true)
	else:
		# 缺图降级：夯土色块（跟 house 缺图同一个规矩，不静默当成功）
		var c := Color(String(sd.get("color", "#8d7a5f")))
		if grade:
			c = _grade(c)
		c = Color(c.r * tint.r, c.g * tint.g, c.b * tint.b, c.a * alpha_mul)
		draw_rect(cap, c, true)
		draw_rect(face, _mulc(c, 0.62), true)


## 院门：两扇木板钉死（任务书 §3.2：没有门瓦 ⇒ 深色木板竖条 + 铁钉）。
## 门画在墙面上（和院墙同一个抬高量），上下各留 2~3px 墙缝，看起来是嵌在墙里。
func _draw_yard_gate(cap: Rect2, face: Rect2, tc: Color, grade: bool) -> void:
	var wood := Color("#6a4a30")
	if grade:
		wood = _grade(wood)
	wood = Color(wood.r * tc.r, wood.g * tc.g, wood.b * tc.b, tc.a)
	var dark := _mulc(wood, 0.55)
	var light := _mulc(wood, 1.55)
	var door := Rect2(cap.position + Vector2(3.0, 2.0), cap.size - Vector2(6.0, 4.0))
	if door.size.x <= 0.0 or door.size.y <= 0.0:
		return
	draw_rect(door, wood, true)
	var n := 5
	for i in range(1, n):
		var x: float = door.position.x + door.size.x * float(i) / float(n)
		draw_rect(Rect2(x, door.position.y, 1.0, door.size.y), dark, true)
	for fy in [0.28, 0.72]:
		draw_rect(Rect2(door.position.x, door.position.y + door.size.y * float(fy),
			door.size.x, 2.0), light, true)
	# 交叉钉条 = 「钉死」这件事唯一一眼能看出来的证据
	draw_line(door.position + Vector2(2.0, door.size.y - 3.0),
		door.position + Vector2(door.size.x - 2.0, 3.0), dark, 3.0)
	draw_line(door.position + Vector2(2.0, 3.0),
		door.position + Vector2(door.size.x - 2.0, door.size.y - 3.0), dark, 2.0)
	for p in [Vector2(3.0, 4.0), Vector2(door.size.x - 5.0, 4.0),
			Vector2(3.0, door.size.y - 6.0), Vector2(door.size.x - 5.0, door.size.y - 6.0)]:
		draw_rect(Rect2(door.position + p, Vector2(2.0, 2.0)), light, true)
	draw_rect(face, dark, true)


## 着色小工具：乘一个系数（>1 变亮、<1 变暗），alpha 不动，结果夹在 0..1。
func _mulc(c: Color, k: float) -> Color:
	return Color(clampf(c.r * k, 0.0, 1.0), clampf(c.g * k, 0.0, 1.0),
		clampf(c.b * k, 0.0, 1.0), c.a)


## 按 label 找 scene 小件贴图。认不出就回 null（回色块）。
static func _prop_tex(frame_id: String, label: String, rad: float) -> Texture2D:
	if label.find("槐") >= 0:
		return AssetDraw.scene_tex(frame_id, "tree")
	if label.find("井") >= 0:
		return AssetDraw.scene_tex(frame_id, "well")
	return null


## 树/井贴图落点：底边对齐圆的底边，宽度 = 直径（画布按等比缩）。
static func _prop_box(center: Vector2, rad: float, tex: Texture2D) -> Rect2:
	var ts := tex.get_size()
	if ts.x <= 0.0 or ts.y <= 0.0:
		return Rect2(center - Vector2(rad, rad), Vector2(rad * 2.0, rad * 2.0))
	var h := rad * 2.0
	var w := h * ts.x / ts.y
	return Rect2(center.x - w * 0.5, center.y + rad - h, w, h)


## 玩家是否站在这栋房子「要剖开看进去」的范围里：wings 本身 + 北侧房檐带。
## 与 _player_inside 同一套口径（整块让开、不做 alpha 渐变，house-spec §4.8.4），
## 只是把范围往北扩出一条檐带 —— 站在房子北面/北院里也能看见室内家具。
## 仍然逐帧现算（同一坐标换帧后 wings 会变），不缓存布尔。
func _player_in_roof_apron(data: Dictionary, hpos: Vector2) -> bool:
	var wings: Array = data.get("wings", [])
	if wings.is_empty():
		return false
	var x0 := INF
	var y0 := INF
	var x1 := -INF
	var y1 := -INF
	for w in wings:
		var ww: Array = w
		var wx := float(ww[0]) * HouseShape.TILE
		var wy := float(ww[1]) * HouseShape.TILE
		x0 = minf(x0, wx)
		y0 = minf(y0, wy)
		x1 = maxf(x1, wx + float(ww[2]) * HouseShape.TILE)
		y1 = maxf(y1, wy + float(ww[3]) * HouseShape.TILE)
	# 矩形：左右各 ROOF_APRON_SIDE，上边再往北 ROOF_APRON_NORTH，下边 = wings 南沿
	var r := Rect2(
		Vector2(hpos.x + x0 - ROOF_APRON_SIDE, hpos.y + y0 - ROOF_APRON_NORTH),
		Vector2(x1 - x0 + ROOF_APRON_SIDE * 2.0, y1 - y0 + ROOF_APRON_NORTH))
	return r.has_point(player_pos)


## 玩家是否站在这栋房子的屋体（wings）内。
## 与时间轴无关、精确判定、不做 alpha 渐变 —— 用户 2026-11-21 拍板（house-spec §4.8.4）。
## 必须拿当前帧的 wings 现算，不能缓存「进屋了」布尔（同一位置换帧后 wings 会变）。
func _player_inside(data: Dictionary, hpos: Vector2) -> bool:
	for w in data.get("wings", []):
		var ww: Array = w
		var wr := Rect2(
			hpos + Vector2(float(ww[0]), float(ww[1])) * HouseShape.TILE,
			Vector2(float(ww[2]), float(ww[3])) * HouseShape.TILE)
		if wr.has_point(player_pos):
			return true
	return false


## 墙体伪 3D（**一行**墙一次画完）。
## 每一格墙画三块（纯垂直抬升，house-spec §4.8.1：屏幕 y = 地面 y − 高度）：
##   本体   (bx, by,            w, TILE)  墙的落地格（被顶面/立面盖住）
##   顶面   (bx, by − h,        w, TILE)  墙顶，抬高 h
##   南立面 (bx, by + TILE − h, w, h)     朝南那一面，高 h
## 北/西墙 h = TILE（32px 全高），东/南墙 h = TILE/2（16px 半高）。
## 顺序不能反 —— 南北相邻的两格，南格的顶面正好盖住北格的立面，反了会看见墙格之间的缝。
## 性能：把同一行 y 上连续、**同高度**的墙格合并成一个矩形（gl_compatibility + Web 导出硬要求）。
## with_body=true 时连墙格本体一起画（缺美术图的降级路径）。
func _draw_walls_row(cells: Array, offset: Vector2, wall_col: Color,
		top_col: Color, with_body: bool) -> void:
	# 按高度分组：只有同高的连续墙格才能合并成一个矩形
	var groups := {}
	for c in cells:
		var cd: Dictionary = c
		var h := float(cd["height"])
		if not groups.has(h):
			groups[h] = []
		groups[h].append(cd["rect"])

	var heights: Array = groups.keys()
	heights.sort()
	for h in heights:
		var row: Array = groups[h]
		row.sort_custom(func(a: Rect2, b: Rect2) -> bool: return a.position.x < b.position.x)
		var hh := float(h)
		# 合并同行的连续段
		var i := 0
		while i < row.size():
			var start: Rect2 = row[i]
			var end_x: float = start.position.x + start.size.x
			var j := i + 1
			while j < row.size():
				var nxt: Rect2 = row[j]
				if absf(nxt.position.x - end_x) < 0.01:
					end_x = nxt.position.x + nxt.size.x
					j += 1
				else:
					break
			var merged_w := end_x - start.position.x
			var bx := start.position.x
			var by := start.position.y
			# 缺图降级：墙格本体也铺上（否则只有立面，地面那格是空的）
			if with_body:
				draw_rect(Rect2(Vector2(bx, by) + offset,
					Vector2(merged_w, HouseShape.TILE)), wall_col)
			# 墙顶面：地面轮廓整体抬高 h（h=32 全高 / h=16 半高）
			draw_rect(Rect2(Vector2(bx, by - hh) + offset,
				Vector2(merged_w, HouseShape.TILE)), top_col)
			# 南立面：墙高 h（正南方向看得见的那一面）
			draw_rect(Rect2(Vector2(bx, by + HouseShape.TILE - hh) + offset,
				Vector2(merged_w, hh)), wall_col)
			i = j


## 屋顶：按 wings 每翼一块，整体抬高 EXTRUDE。
## 翼必须按 y 从小到大画（南翼压北翼檐，house-spec §0.2）。
func _draw_roof(data: Dictionary, hpos: Vector2, offset: Vector2, tint: Color,
		alpha_mul: float, grade: bool, tex_roof: Texture2D) -> void:
	var wings: Array = data.get("wings", [])
	if wings.is_empty():
		return
	# 玩家在 wings 内 → 屋顶整块消失（house-spec §4.8.4，娃娃屋剖视，无渐变）
	# 2026-11-26：北侧房檐带同样让开 —— 站在房子北面（含檐下、北院）必须看得见室内，
	# 否则从北侧只能看见一片屋顶，"进去看家具" 这条玩法在北侧完全不可达。
	if _player_inside(data, hpos) or _player_in_roof_apron(data, hpos):
		return
	var roof_col := _shade(ROOF_COLOR, tint, alpha_mul, grade)
	var ridge_col := _shade(ROOF_RIDGE, tint, alpha_mul, grade)
	var eave_col := _shade(ROOF_EAVE, tint, alpha_mul, grade)

	var sorted_wings := wings.duplicate()
	sorted_wings.sort_custom(func(a: Array, b: Array) -> bool: return int(a[1]) < int(b[1]))

	for w in sorted_wings:
		var ww: Array = w
		var wx := float(ww[0])
		var wy := float(ww[1])
		var wpx := float(ww[2]) * HouseShape.TILE
		var wpy := float(ww[3]) * HouseShape.TILE
		# 外扩 1px 做出檐，整体抬高 EXTRUDE
		var r := Rect2(Vector2(hpos.x + wx * HouseShape.TILE - 1.0, hpos.y + wy * HouseShape.TILE - 1.0 - EXTRUDE) + offset,
			Vector2(wpx + 2.0, wpy + 2.0))
		draw_rect(r, roof_col, true)
		# 屋脊：沿该翼长轴，亮一档
		if wpx >= wpy:
			var ry := r.position.y + r.size.y * 0.5
			draw_line(Vector2(r.position.x, ry), Vector2(r.position.x + r.size.x, ry), ridge_col, 2.0)
		else:
			var rx := r.position.x + r.size.x * 0.5
			draw_line(Vector2(rx, r.position.y), Vector2(rx, r.position.y + r.size.y), ridge_col, 2.0)
		# 檐边：底边暗一档
		draw_line(Vector2(r.position.x, r.position.y + r.size.y),
			Vector2(r.position.x + r.size.x, r.position.y + r.size.y), eave_col, 1.0)

	# 有美术屋顶图：整张铺上去（画布高 = lot_h + TILE，顶部多出的一格是墙+屋顶）
	if tex_roof != null:
		var lot0 := HouseShape.lot_rect(data, Vector2.ZERO)
		var tc := Color.WHITE
		if grade:
			tc = _grade(tc)
		tc = Color(tc.r * tint.r, tc.g * tint.g, tc.b * tint.b, alpha_mul)
		draw_texture_rect(tex_roof,
			Rect2(Vector2(hpos.x, hpos.y - EXTRUDE) + offset,
				Vector2(lot0.size.x, lot0.size.y + EXTRUDE)), false, tc)


## 对一个颜色应用 grade（去饱和+年代染色）、tint、alpha 系数。
func _shade(col: Color, tint: Color, alpha_mul: float, grade: bool) -> Color:
	var c := col
	if grade:
		c = _grade(c)
	return Color(c.r * tint.r, c.g * tint.g, c.b * tint.b, c.a * alpha_mul)


func _draw_label(text: String, at: Vector2, bg: Color) -> void:
	var lum := bg.get_luminance()
	var col := Color(0.05, 0.05, 0.05, 0.75) if lum > 0.45 else Color(0.95, 0.95, 0.9, 0.7)
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, col)


func _draw_vignette() -> void:
	var steps := 10
	var depth := 56.0
	for i in steps:
		var t := float(i) / float(steps)
		var a := 0.055 * (1.0 - t) * (1.0 - t) * 6.0
		var inset := depth * t
		var col := Color(0, 0, 0, clampf(a, 0.0, 0.5))
		var r := Rect2(inset, inset, size.x - inset * 2.0, size.y - inset * 2.0)
		draw_rect(r, col, false, depth / float(steps) + 1.0)


## 画一个 NPC（N2 §4.5）：有真图走真图，没图走占位色块。
## 与玩家同口径：pos 是**脚底中心**，图形向上长；facing == "right" 时水平翻转。
## 颜色一律过 _shade()（年代染色 / 时间轴斜向通道都靠它）——本函数不许自己乘 tint。
## 贴图优先认 res://assets/npc/<id>_<frame>.png（N3 分年代），读不到再退旧 res://assets/npc/<id>.png
## （美术未到 ⇒ 走占位分支；真图到位不用改代码）。
func _draw_npc(np: Dictionary, offset: Vector2, tint: Color,
		alpha_mul: float, grade: bool) -> void:
	var p: Vector2 = np["pos"]
	var nid := String(np.get("id", ""))
	# 缓存 key 必须带帧名，否则 a1 的 w1 会被 a3 的 w1 顶掉。
	var fid := String(frame.id) if frame != null else ""
	var path := "res://assets/npc/%s_%s.png" % [nid, fid]
	if fid == "" or not ResourceLoader.exists(path):
		path = "res://assets/npc/%s.png" % nid      # 兜底：旧图
	var key := nid + "@" + fid
	if ResourceLoader.exists(path):
		var tex: Texture2D = _npc_tex_cache.get(key)
		if tex == null:
			tex = load(path)
			_npc_tex_cache[key] = tex
		if tex != null:
			var tc := _shade(Color.WHITE, tint, alpha_mul, grade)
			# 尺寸跟贴图走，不写死 32×32：主角 32×32→32×64 之后 NPC 也升到 32×64，
			# 硬编码会把 64 高的图压回 32 高。脚底锚点仍是 p.y（向上长）。
			var tw := float(tex.get_width())
			var th := float(tex.get_height())
			var dst := Rect2(Vector2(p.x - tw * 0.5, p.y - th) + offset, Vector2(tw, th))
			var src := Rect2(Vector2.ZERO, Vector2(tex.get_width(), tex.get_height()))
			if String(np.get("facing", "left")) == "right":
				# 水平翻转：把画布原点搬到 dst 右沿、x 轴取反，再按原点画同一个矩形。
				# 之后立刻复位 —— draw_set_transform 会一直影响后续 draw_* 调用。
				draw_set_transform(Vector2(dst.position.x + dst.size.x, dst.position.y),
					0.0, Vector2(-1.0, 1.0))
				draw_texture_rect_region(tex, Rect2(Vector2.ZERO, dst.size), src, tc)
				draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			else:
				draw_texture_rect_region(tex, dst, src, tc)
			return
	# ---- 占位色块（美术未到的兜底，§4.5）----
	var cols := {
		"w1": Color("#7d6a52"), "w2": Color("#6a5a70"), "m1": Color("#5a6a5a"),
		"m2": Color("#6a5a46"), "w3": Color("#8a7a6a"), "m3": Color("#4a5a72"),
	}
	var base: Color = cols.get(nid, Color("#6a5a52"))
	var body := _shade(base, tint, alpha_mul, grade)
	var edge := _shade(base.darkened(0.45), tint, alpha_mul, grade)
	var body_r := Rect2(Vector2(p.x - 8.0, p.y - 22.0) + offset, Vector2(16.0, 22.0))
	var head_c := p + Vector2(0.0, -26.0) + offset
	draw_rect(body_r, body, true)
	draw_rect(body_r, edge, false, 1.0)
	draw_circle(head_c, 7.0, body)
	draw_circle(head_c, 7.0, edge, false, 1.0)
