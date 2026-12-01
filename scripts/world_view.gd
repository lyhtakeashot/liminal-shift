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

const SHOW_DEBUG_LABELS := false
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

## 树（老槐）的贴图（2026-12-01 用户两次反馈）。
## 第一版是正侧视剪影（看得见树干与根），放在俯视地图上就是一张立牌，而且冠底那截
## 树干把冠往上顶，看起来根不在环岛圆心。现在贴图是**纯冠面俯视**：没有树干、没有根，
## 内容在画布正中居中 —— `_prop_box` 按底边对齐圆的底边、画布是正方形，
## 于是冠心正好落在圆的圆心。冠面本身是圆的，所以不再横向收窄（K=1.0）。
const TREE_WIDTH_K := 1.0
## 树池土色（环岛中间种树那块，2026-12-01 用户：「为什么不能泥土」）。
const SOIL_FILL := Color("#6b5a45")
const SOIL_EDGE := Color("#4a3d2e")
const SOIL_DARK := Color("#5a4a37")
const SOIL_LIGHT := Color("#7d6b52")

## 室内地面压暗系数（2026-11-29 用户反馈「屋里屋外一个色，看不出在屋里」）。
## 只乘在**地板瓦**的调制色上：院子草皮和地图地面同色同相位，一点不动。
## 0.86 是实测的一档：再低屋里就发黑（地板上还有家具/线索框要看清）。
const FLOOR_DARKEN := 0.86

## ── 室内视图（2026-11-29 用户口径，lead 二次更正：不是半透压暗，是「进屋只看见这一栋」）──
## 做法：坐标 1:1 不变，照常画完整帧，最后叠一层**不透明黑**，只挖出**当前这一栋的屋体
## （wings）**：屋里正常亮度，屋外一律纯黑（看不到院子/邻居/树/路/NPC）。
##   挖空区北沿抬一个 EXTRUDE —— 墙顶面与 base 图的「墙高那一格」都画在 hpos.y − 32，
##   正好卡在 hpos.y 会把墙顶削掉（见 _draw_house_base / _draw_roof）。
## 判定只认 _player_inside()（= 玩家所在**格**的 grid_of 分类，见该函数；2026-11-30 起
## 不再用「wings 矩形」），与「屋顶让开」同一口径：
## 站在院子里不算进屋（院子是室外，不该黑屏），走出门口自然退出；四合院天井算屋里。
## 不改绘制顺序、不碰 HUD（HUD 是另一个节点）、不重置玩家坐标。
## interior_alpha 是 var 不是 const：测试要拿 0.0 当「无遮罩」基线，现场也方便临时关。
const INTERIOR_FEATHER := 16.0     # 边缘柔化半格（纯黑与屋体之间的过渡，避免锯齿感）
const INTERIOR_STEPS := 2          # 渐变段数
const INTERIOR_FADE_TIME := 0.15   # 出入转场时长（秒）⇒ 60fps 下 9 帧
const INTERIOR_MARGIN := 4096.0    # 纯黑向外画多远（盖住任何视口 + 相机滑出地图的那截）
var interior_alpha := 1.0

## base 图里院子草皮的底色 = _ref/art/pixel_lib.py 的 PAL["grass"][1]（#74843f）。
## 逐栋的院子配色存在 _gen_shells.py 的 STYLE 表里（grass / dirt），代码里没有第二份，
## 所以运行时**读 base 图的像素**判定哪一格是草 —— 见 _cell_is_grass()。
const YARD_GRASS := Color8(116, 132, 63)
const YARD_GRASS_TOL := 6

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

# 房子贴图缓存：id → {base, roof}（null = 没有图；只查一次；不每帧 load 刷 ERROR）
static var _tex_cache := {}

# base 图的 CPU 像素缓存：sid → Image（null = 没图）。只用来读院子草皮掩码。
static var _base_img_cache := {}

# 房子地面格缓存：`sid|x|y` → {floor: Array[Rect2], yard: Array[Rect2]}（世界坐标、32px 对齐）
static var _ground_cache := {}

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

# 本帧「走近的线索家具」矩形（屏幕坐标）。_draw_furniture 只往里收，
# 由 _draw() 最后统一画，避免被墙体/房顶盖住。
var _clue_hints: Array = []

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

# 室内视图运行状态：_iv_alpha 当前不透明度（0=户外，1=纯黑遮罩已满），
# _iv_target 目标值，_iv_hole 挖空矩形（世界坐标；进屋那一刻取定，淡出期间保持不跳位）。
var _iv_alpha := 0.0
var _iv_target := 0.0
var _iv_hole := Rect2()
var _iv_dirty := true
# 转场：_iv_alpha 从 _iv_from 线性走到 _iv_target（_iv_t 0→1）；_iv_curtain 是盖在最上面的
# 全屏黑幕，走 0→1→0 的三角波 —— 屋体比视口小的时候相机会「居中」瞬移到一个具体位置，
# 瞬移发生在黑幕最厚的那一帧，玩家看不到跳切。
var _iv_from := 0.0
var _iv_t := 0.0
var _iv_curtain := 0.0
var _iv_fading := false
# 当前处于室内视图的房屋 id / 它的世界锚点（"" = 户外）。纯诊断 + 相机/时间轴要用。
var interior_house := ""
var interior_pos := Vector2.ZERO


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
	_iv_dirty = true   # 换帧后 wings 会变 ⇒ 进没进屋要重算
	queue_redraw()


func set_year_tint(c: Color) -> void:
	year_tint = c
	queue_redraw()


## 玩家位置变了才重画（每帧都在调，必须做等值判断，否则整页每帧重绘）。
func set_player_pos(p: Vector2) -> void:
	if p.is_equal_approx(player_pos):
		return
	player_pos = p
	_iv_dirty = true   # 进/出屋只看玩家坐标
	queue_redraw()


## 玩家状态通路（排序需要的全套）：pos / facing / walking / walk_phase / phasing / time_mode。
## 任何一项变了才重画；走路时 walk_phase 一直在变 → 本来也会因为位置变而重绘，不额外花钱。
## phasing 在第 5 位（这个位置原本放撞墙后仰量）：虚化的半透明由 player.gd 自己按这个布尔算。
func set_player_state(p: Vector2, facing: Vector2, walking: bool, walk_phase: float,
		phasing: bool, is_time: bool) -> void:
	var moved := not p.is_equal_approx(player_pos)
	var changed := moved \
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
	if moved:
		_iv_dirty = true    # 进/出屋只看玩家坐标（朝向/脚步不用重算）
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
	_clue_hints.clear()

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
		_draw_interior_view()
		_draw_clue_hints()
		return

	# 色差：红往左、青往右，各偏 1px，低透明度
	_draw_scene(Vector2(-1, 0), Color(1.0, 0.55, 0.55, 1.0), 0.45, true)
	_draw_scene(Vector2(1, 0), Color(0.55, 0.85, 1.0, 1.0), 0.45, true)
	_draw_scene(Vector2.ZERO, Color(1, 1, 1, 1), 1.0, true)

	# 室内视图的纯黑遮罩压在整帧之上（含三遍色差），暗角再压在它之上。
	_draw_interior_view()
	_draw_clue_hints()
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
				# 石坝：32×64 挡水墙瓦按世界坐标**平铺**（坝 rect 256×128 = 8×2 块整瓦，
				# 不切边、不缩放 ⇒ 1 贴图像素仍是 1 屏幕像素）。
				# 原来贴的 dam.png 是「水 + 一排石头 + 水」的一体图，只能整张拉伸，
				# 坝一长石头就跟着变形；改成纯石砌瓦后水面交给底下的河 polygon。
				var r: Array = sd.get("rect", [0, 0, 0, 0])
				var rect := Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
				var dtex := AssetDraw.dam_tex()
				if dtex != null:
					draw_texture_rect(dtex, Rect2(rect.position + offset, rect.size), true, sc)
				else:
					# 缺新瓦时退回旧的整张 dam.png（asset_draw_check 断言它必须存在）
					var ot := AssetDraw.scene_tex(frame.id, "dam")
					if ot != null:
						draw_texture_rect(ot, Rect2(rect.position + offset, rect.size), false, sc)
					else:
						draw_rect(Rect2(rect.position + offset, rect.size), c, true)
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
	const BLOCK := 512.0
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
						PackedVector2Array([(q0 - org) / float(tex.get_width()), (q1 - org) / float(tex.get_width()),
								(q2 - org) / float(tex.get_width()), (q3 - org) / float(tex.get_width())]),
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
			_draw_prop(e["sd"], offset, tint, alpha_mul, grade, int(e.get("si", 0)))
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
	for si in frame.shapes.size():
		var sd: Dictionary = frame.shapes[si]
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
				# 纯地面贴花（跑道等，solid=false）：**永远排在最前面画**（＝压在底下）。
				# 它们的 sort_y 本来是「占地南沿」，那等于「比站在它上面的玩家更靠前」⇒
				# 画在玩家身上（用户 2026-12-01 报「操场的图层出现在了玩家之上」）。
				# 贴花是画在地上的图案，任何时候都该在人和家具之下，所以给最小键。
				for f in HouseShape.furniture_rects(data, hpos):
					var fr: Rect2 = f["rect"]
					var f_decal := not bool((f as Dictionary).get("solid", true))
					ents.append({
						"kind": "furniture", "f": f,
						"sort_y": -1.0e9 if f_decal else fr.end.y, "seq": ents.size(),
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
						# si：路标按 shape 下标轮换变体（坐标哈希会全撞同一个值）
						"si": si,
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
	# 前景重贴**不许盖掉**已经贴过地面瓦的格子（院子草皮 / 室内地板）。
	# 生成器把墙带画满 64 高（本格 + 上一行），所以一条带会扫到北边那一格；
	# 而院子/天井那种「几何上是墙、画面上是草」的格子，base 图里就是草 ——
	# 重贴会把我刚铺的草瓦重新盖成草稿平涂草（沈家天井四边各一圈就是这么来的）。
	var masks := _ground_spans(sid, data, hpos)
	var fl: Dictionary = masks.get("fl", {})
	var yd: Dictionary = masks.get("yd", {})
	# cells 属同一行（_collect_front 已按行拆分）；先逐格定档，再按档合并连续段：
	#   2 = 整条 64 高（本格 + 上一行都重贴）
	#   1 = 只重贴本格 32 高（上一行是地面瓦，不能盖）
	#   0 = 跳过（本格本身就是地面瓦）
	var gy := int((cells[0] as Dictionary)["cell"].y)
	# cells 是**房基局部格**（lot 0 起），地面掩码用的是**世界格**
	# （= lot 所在的世界格原点 lx/ly + 局部格）⇒ 比对前要加回世界原点。
	# 注意原点不是 lot[0]（那是数据里的 0 起算量），而是 hpos / 32。
	var wx0 := int(round(hpos.x / HouseShape.TILE))
	var wy0 := int(round(hpos.y / HouseShape.TILE))
	var kinds: Array = []
	# 合拢态的封墙格（house-variants §B）：base 图里那几格画的是**暗龛凹槽**，照贴就等于
	# 把「已封死」画成「有个洞」。这几格不贴自己那一条，改贴**同行东邻真墙格**的砖面
	# （同一张 base 图、同样 64 高的带）⇒ 看上去就是一整堵墙，不用新美术、不动 PNG。
	var sealed := {}
	for sc in HouseShape.sealed_cells(data):
		sealed[sc] = true
	var patch: Array = []
	for c in cells:
		var cell: Vector2i = (c as Dictionary)["cell"]
		var wcell := Vector2i(cell.x + wx0, cell.y + wy0)
		var up := Vector2i(wcell.x, wcell.y - 1)
		if sealed.has(cell):
			if not (fl.has(wcell) or yd.has(wcell)):
				patch.append({"cell": cell, "half": fl.has(up) or yd.has(up)})
			kinds.append([cell.x, 0])
			continue
		var k := 2
		if fl.has(wcell) or yd.has(wcell):
			k = 0
		elif fl.has(up) or yd.has(up):
			k = 1
		kinds.append([cell.x, k])
	kinds.sort()
	# 封墙格的补墙（逐格贴，不能并进下面的横向合并：源 x 与落点 x 差一格）。
	for p in patch:
		var pc: Vector2i = p["cell"]
		var prows := 1 if bool(p["half"]) else 2
		# 砖面来自同行**东邻**；东邻越出 lot 时退回西邻。
		var don := pc.x + 1 if pc.x + 1 <= int(lot[2]) else pc.x - 1
		var sox := don - x0
		var dox := pc.x - x0
		var doy := gy - y0
		draw_texture_rect_region(tex,
			Rect2(Vector2(hpos.x + float(dox) * HouseShape.TILE,
				hpos.y + float(doy) * HouseShape.TILE
					- HouseShape.TILE * float(prows - 1)) + offset,
				Vector2(HouseShape.TILE, HouseShape.TILE * float(prows))),
			Rect2(float(sox) * HouseShape.TILE,
				float(doy) * HouseShape.TILE + HouseShape.TILE * float(2 - prows),
				HouseShape.TILE, HouseShape.TILE * float(prows)),
			tc)
	var i := 0
	while i < kinds.size():
		var start := int((kinds[i] as Array)[0])
		var kind := int((kinds[i] as Array)[1])
		var j := i + 1
		while j < kinds.size() and int((kinds[j] as Array)[0]) == start + (j - i) \
				and int((kinds[j] as Array)[1]) == kind:
			j += 1
		if kind > 0:
			var ox := start - x0
			var oy := gy - y0
			var w := j - i
			# dst 用与 _draw_house_base 完全相同的落点公式 (hpos.x+cx, hpos.y−EXTRUDE+cy)：
			# 重贴的像素 = 背景那一段墙（cap + facade，生成器画满 64 高），逐点相同。
			# 整条：本格 + 上方一格；半条：只有本格（上方那格是地面瓦，盖不得）。
			var rows := 2 if kind == 2 else 1
			var hgt := HouseShape.TILE * float(rows)
			var src := Rect2(float(ox) * HouseShape.TILE,
				float(oy) * HouseShape.TILE + HouseShape.TILE * float(2 - rows),
				float(w) * HouseShape.TILE, hgt)
			var dst := Rect2(Vector2(hpos.x + float(ox) * HouseShape.TILE,
				hpos.y + float(oy) * HouseShape.TILE
					- HouseShape.TILE * float(rows - 1)) + offset,
				Vector2(float(w) * HouseShape.TILE, hgt))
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
		# 立着的树（2026-12-01 第四次返工后）：贴图改成 3/4 视角的完整树，
		# 树干**底边**钉在圆心 ⇒ 深度键就是圆心本身（+1 避免与脚下物件打平）。
		# 树冠从此在圆心北侧展开：站在树南边的人会被冠压住（正确），
		# 站在树北边的人不会被冠盖住（也正确，因为冠在他身后）。
		return center_y + 1.0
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
	# V9 边界装饰房：三个固定房位（位1 陆家 / 位2 周家 / 位3 郑家），五帧同一 lot/pos，
	# 贴图**按帧取该帧实有、且体量最接近的那一族的图**（FAMILY 是全局表 ⇒ 一位一帧一个
	# id，三位共 15 个，全部指向 assets/village/houses/<族>/<帧>_*.png 里已有的图）。
	# 年代缺口（位1：1976 后陆家没了；位2：2026 无周家图；位3：郑家只在 2001 有图）用
	# 同体量的近族老楼图顶替，不另造美术 —— 三栋都不可进，观感差异写在 FEEDBACK 里。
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
		# base 图里的院子是**草稿期**的平涂草皮 + 平涂室内地板，这里补一层正式瓦
		_draw_house_ground(sid, data, hpos, offset, tint, alpha_mul, grade)
		if offset == Vector2.ZERO:
			_draw_label(sid, lot.position + Vector2(2, 12), HouseShape.LOT_OUTLINE)
		return

	# ---- 第 1 层：lot 底色（院子 + 地面，可走）----
	draw_rect(Rect2(lot.position + offset, lot.size),
		_shade(HouseShape.YARD_COLOR, tint, alpha_mul, grade), true)
	draw_rect(Rect2(lot.position + offset, lot.size),
		_shade(HouseShape.LOT_OUTLINE, tint, alpha_mul, grade), false, 2.0)

	# ---- 第 2 层：房间色块（缺地板瓦时的降级；有瓦时会被下面那层盖住）----
	for room in HouseShape.room_rects(data, hpos):
		var rc: Color = HouseShape.ROOM_COLORS.get(String(room["color_key"]), Color("#6b5842"))
		draw_rect(Rect2(room["rect"].position + offset, room["rect"].size),
			_shade(rc, tint, alpha_mul, grade), true)

	# ---- 第 3 层：院子草皮 + 室内地板瓦（正式地面，盖在色块之上）----
	_draw_house_ground(sid, data, hpos, offset, tint, alpha_mul, grade)

	if offset == Vector2.ZERO:
		_draw_label(sid, lot.position + Vector2(2, 12), HouseShape.LOT_OUTLINE)


## 房子的地面：院子草皮 + 室内地板（2026-11-29，用户反馈「还是草稿色块」）。
##
## 院子：直接平铺**当年那张** ground_aX 瓦（不新造草），世界坐标对齐 ⇒
## 与地图上的草地同相位、无缝；屋子里外是同一片草。
## 室内：平铺 floor_aX 新瓦（lab/_mk_floor.py 生成），压暗 FLOOR_DARKEN。
##
## 相位：所有段都从 32 的整数倍开始（房子 pos 与格宽都是 32 的倍数），
## `draw_texture_rect(..., true)` 的铺贴原点就是段的左上角 ⇒ 与地图 /
## 相邻房间的相位完全一致，接缝处不会错位。
func _draw_house_ground(sid: String, data: Dictionary, hpos: Vector2,
		offset: Vector2, tint: Color, alpha_mul: float, grade: bool) -> void:
	var cells := _ground_spans(sid, data, hpos)
	var sc := _scene_tex_color(tint, alpha_mul, grade)

	var gtex := AssetDraw.ground_tex(frame.id)
	if gtex != null:
		for sp in cells["yard"]:
			var yr: Rect2 = sp
			draw_texture_rect(gtex, Rect2(yr.position + offset, yr.size), true, sc)

	var ftex := AssetDraw.floor_tex(frame.id)
	if ftex == null:
		return   # 缺地板瓦 → 保留房子原有的房间色块（C4 降级，不报错）
	var fc := Color(sc.r * FLOOR_DARKEN, sc.g * FLOOR_DARKEN, sc.b * FLOOR_DARKEN, sc.a)
	for sp2 in cells["floor"]:
		var fr: Rect2 = sp2
		draw_texture_rect(ftex, Rect2(fr.position + offset, fr.size), true, fc)


## 房子的地面格 → 世界坐标横段（缓存）。同一条横线上连着的格合并成一段，
## 绘制调用从「上千格」降到「几十段」，而 tile=true 的相位与逐格贴完全一致。
##
## floor = 室内地面格：grid 是 '.'（true 室内）**且**落在 color_key 非 yard/field
##         的房间矩形里 —— 后者用来排掉天井/操场（它们是室外，不能铺室内地板）。
## yard  = 院子草皮格：有 base 图时按像素判定（见 _cell_is_grass），
##         没图时退回 grid 的 ' '（纯色降级路径，不猜颜色）。
static func _ground_spans(sid: String, data: Dictionary, hpos: Vector2) -> Dictionary:
	var key := "%s|%d|%d" % [sid, int(hpos.x), int(hpos.y)]
	if _ground_cache.has(key):
		return _ground_cache[key]

	var T := HouseShape.TILE
	var lot := HouseShape.lot_rect(data, hpos)
	var lx := int(round(lot.position.x / T))
	var ly := int(round(lot.position.y / T))
	var w := int(round(lot.size.x / T))
	var h := int(round(lot.size.y / T))
	var grid := HouseShape.grid_of(data)

	# 室内房间格（世界格坐标）：只有这些格子允许铺地板
	var indoor := {}
	for r in HouseShape.room_rects(data, hpos):
		if _is_outdoor_key(String(r["color_key"])):
			continue
		var rr: Rect2 = r["rect"]
		var y0 := int(round(rr.position.y / T))
		var y1 := int(round(rr.end.y / T))
		var x0 := int(round(rr.position.x / T))
		var x1 := int(round(rr.end.x / T))
		for cy in range(y0, y1):
			for cx in range(x0, x1):
				indoor[Vector2i(cx, cy)] = true

	var img := _base_image(sid)
	var floor_spans: Array = []
	var yard_spans: Array = []
	# 逐格集合（Vector2i → true）：`_draw_art_wall_strips` 要靠它避让，
	# 否则前景重贴墙带会把这些格子重新盖回 base 图的草稿平涂色。
	var fl: Dictionary = {}
	var yd: Dictionary = {}
	for j in h:
		var f_run := -1
		var y_run := -1
		var roww := ""
		if j < grid.size():
			roww = String(grid[j])
		for i in w:
			var ch := ""
			if i < roww.length():
				ch = roww[i]
			var cell := Vector2i(lx + i, ly + j)
			var is_floor := ch == "." and indoor.has(cell)
			var is_yard := false
			if not is_floor:
				if img != null:
					is_yard = _cell_is_grass(img, i, j)
				else:
					is_yard = ch == " "
			if is_floor and f_run < 0:
				f_run = i
			elif not is_floor and f_run >= 0:
				floor_spans.append(Rect2(float(lx + f_run) * T, float(ly + j) * T,
					float(i - f_run) * T, T))
				f_run = -1
			if is_floor:
				fl[cell] = true
			if is_yard:
				yd[cell] = true
			if is_yard and y_run < 0:
				y_run = i
			elif not is_yard and y_run >= 0:
				yard_spans.append(Rect2(float(lx + y_run) * T, float(ly + j) * T,
					float(i - y_run) * T, T))
				y_run = -1
		if f_run >= 0:
			floor_spans.append(Rect2(float(lx + f_run) * T, float(ly + j) * T,
				float(w - f_run) * T, T))
		if y_run >= 0:
			yard_spans.append(Rect2(float(lx + y_run) * T, float(ly + j) * T,
				float(w - y_run) * T, T))

	var out := {"floor": floor_spans, "yard": yard_spans, "fl": fl, "yd": yd}
	_ground_cache[key] = out
	return out


## 天井 / 操场这类**室外**房间：不铺室内地板（屋里才压暗、才有地板纹）。
static func _is_outdoor_key(ck: String) -> bool:
	return ck == "yard" or ck == "field"


## base 图一格是不是院子草皮：格中心 7×7 采样取众数色，比对 PAL["grass"][1]。
## base 图画布顶部多出一格（EXTRUDE 的墙面），所以格 (i,j) 的像素起点是
## (i*32, 32 + j*32)。
static func _cell_is_grass(img: Image, i: int, j: int) -> bool:
	var px := i * 32 + 12
	var py := 32 + j * 32 + 12
	if px + 6 >= img.get_width() or py + 6 >= img.get_height():
		return false
	var counts := {}
	var best_n := 0
	var best_key := 0
	for yy in range(0, 7, 2):
		for xx in range(0, 7, 2):
			var c := img.get_pixel(px + xx, py + yy)
			var k := (c.r8 << 16) | (c.g8 << 8) | c.b8
			var n := int(counts.get(k, 0)) + 1
			counts[k] = n
			if n > best_n:
				best_n = n
				best_key = k
	return absi((best_key >> 16) - YARD_GRASS.r8) <= YARD_GRASS_TOL \
		and absi(((best_key >> 8) & 0xFF) - YARD_GRASS.g8) <= YARD_GRASS_TOL \
		and absi((best_key & 0xFF) - YARD_GRASS.b8) <= YARD_GRASS_TOL


## base 图的 CPU 像素（只为读院子草皮掩码，取一次缓存）。
## 贴图导入是 compress/mode=0（无损）⇒ CompressedTexture2D.get_image() 拿得到。
static func _base_image(sid: String) -> Image:
	if _base_img_cache.has(sid):
		return _base_img_cache[sid]
	var img: Image = null
	var tex: Texture2D = _house_tex(sid)["base"]
	if tex != null:
		img = tex.get_image()
	_base_img_cache[sid] = img
	return img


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
		# 线索家具：四角刻线，不再画 1px 整框。
		# 整框在 1× 下只有 1 屏幕像素、玩家根本看不见，进屋放大后又变成难看的一圈；
		# 四角各 4px 的 L 形，既在小尺寸下可辨，也不把家具围死。
		if bool(f["clue"]):
			_draw_clue_ticks(fr, offset, _shade(HouseShape.CLUE_COLOR, tint, alpha_mul, grade))
	else:
		draw_rect(Rect2(fr.position + offset, fr.size),
			_shade(fc, tint, alpha_mul, grade), true)

	# 线索物「可以查」的提示（2026-12-01，用户：玩家不知道哪些东西能探索）。
	# 只在 3 格内出现：远处常亮会让满屏都是标记，反而失去指引作用；
	# 走近才亮，等于教玩家「走近看看」这条规则（收集状态这里拿不到 house_id，
	# 所以已查过的也还会亮——那一次点亮仍然有用：线索可以反复复查）。
	# 只收集、不在这里画：家具先于墙体/房顶绘制，画在这里会被墙顶盖住。
	if bool(f["clue"]) and alpha_mul >= 0.999:
		var ctr2 := fr.position + fr.size * 0.5
		if player_pos.distance_to(ctr2) <= 3.0 * HouseShape.TILE:
			_clue_hints.append(Rect2(fr.position + offset, fr.size))

	if offset == Vector2.ZERO:
		_draw_label(String(f["name"]),
			fr.position + offset + Vector2(2, 10), HouseShape.WALL_COLOR)


## 走近线索家具时头顶的小菱形：上下浮动 1px、透明度呼吸。
## 画的是硬边像素菱形（不旋转、不用圆），与整体像素质感一致。
## 统一在整帧最后画，避免被墙体/房顶盖住。
func _draw_clue_hints() -> void:
	if _clue_hints.is_empty():
		return
	var t := float(Time.get_ticks_msec()) / 1000.0
	var bob := sin(t * 3.2) * 1.2
	var a := 0.58 + 0.30 * (0.5 + 0.5 * sin(t * 3.2))
	var dark := Color(0.09, 0.08, 0.06, a * 0.9)
	var col := Color(1.0, 0.85, 0.48, a)
	for h in _clue_hints:
		var r: Rect2 = h
		var cx := r.position.x + r.size.x * 0.5
		var cy := r.position.y - 9.0 + bob
		# 1px 深色外轮廓（先画，略大一圈），保证在草地/砖地/地板三种底上都看得见
		draw_rect(Rect2(cx - 1.0, cy - 4.0, 3.0, 1.0), dark, true)
		draw_rect(Rect2(cx - 3.0, cy - 2.0, 7.0, 1.0), dark, true)
		draw_rect(Rect2(cx - 4.0, cy - 1.0, 9.0, 2.0), dark, true)
		draw_rect(Rect2(cx - 3.0, cy + 1.0, 7.0, 1.0), dark, true)
		draw_rect(Rect2(cx - 1.0, cy + 2.0, 3.0, 1.0), dark, true)
		# 本体：金黄色的实心菱形
		draw_rect(Rect2(cx, cy - 3.0, 1.0, 1.0), col, true)
		draw_rect(Rect2(cx - 2.0, cy - 1.0, 5.0, 1.0), col, true)
		draw_rect(Rect2(cx - 1.0, cy, 3.0, 1.0), col, true)
		draw_rect(Rect2(cx, cy + 1.0, 1.0, 1.0), col, true)


## 线索家具的四角刻线（L 形，臂长 4px、粗 1px）。
## 家具太小（任一边 < 10px）时退回整框描边，否则四个 L 会糊成一坨。
func _draw_clue_ticks(fr: Rect2, offset: Vector2, c: Color) -> void:
	var r := Rect2(fr.position + offset, fr.size)
	var arm := 4.0
	if r.size.x < 10.0 or r.size.y < 10.0:
		draw_rect(r, c, false, 1.0)
		return
	var x0 := r.position.x
	var y0 := r.position.y
	var x1 := r.position.x + r.size.x
	var y1 := r.position.y + r.size.y
	# 左上
	draw_rect(Rect2(x0, y0, arm, 1.0), c, true)
	draw_rect(Rect2(x0, y0, 1.0, arm), c, true)
	# 右上
	draw_rect(Rect2(x1 - arm, y0, arm, 1.0), c, true)
	draw_rect(Rect2(x1 - 1.0, y0, 1.0, arm), c, true)
	# 左下
	draw_rect(Rect2(x0, y1 - 1.0, arm, 1.0), c, true)
	draw_rect(Rect2(x0, y1 - arm, 1.0, arm), c, true)
	# 右下
	draw_rect(Rect2(x1 - arm, y1 - 1.0, arm, 1.0), c, true)
	draw_rect(Rect2(x1 - 1.0, y1 - arm, 1.0, arm), c, true)


## 立着的圆物件：树（加树干、树冠抬升）或井/水塘（平画）。
##
## 美术 scene 小件：老井 / 老槐 各有一张图，贴图**按半径居中**、
## 底边对齐圆的底边（和现有色块占位同一位置，占位大小不变）。
## 缺图 → 回原来的色块画法。
func _draw_prop(sd: Dictionary, offset: Vector2, tint: Color,
		alpha_mul: float, grade: bool, si: int = 0) -> void:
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
			var is_tree_tex := label.find("槐") >= 0
			# 树：贴图是 3/4 视角的完整树（含树干、主枝）。**树干底边钉在圆心** ——
			# 圆心就是环岛中心，树长在那儿；冠面自然往北展开。以前按半径居中铺
			# 是「俯视看见冠面」的口径，用户否掉了（「不还是个球吗」）。
			var box := _prop_box_tex(center, tex) if is_tree_tex \
				else _prop_box(center, rad, tex, false)
			if is_tree_tex:
				var nw := box.size.x * TREE_WIDTH_K
				box = Rect2(Vector2(box.position.x + (box.size.x - nw) * 0.5, box.position.y),
					Vector2(nw, box.size.y))
				# 树池：环岛中间种树那块是土。**只留树干周围一小圈** ——
				# 以前取 1.12 倍半径是想让「俯视的冠面」露一圈土，但树改成 3/4 立绘
				# 以后冠面不再铺在地上：一个大土圆盘只会把树干和整座环岛糊成一摊泥。
				var soil := rad * 0.30
				draw_circle(center + offset, soil + 1.5, _shade(SOIL_EDGE, tint, alpha_mul, grade))
				draw_circle(center + offset, soil, _shade(SOIL_FILL, tint, alpha_mul, grade))
				var rs := int(center.x) * 73856093 ^ int(center.y) * 19349663
				for _i in 46:
					rs = (rs * 1103515245 + 12345) & 0x7fffffff
					var ux := float((rs >> 8) % 1000) / 1000.0
					rs = (rs * 1103515245 + 12345) & 0x7fffffff
					var uy := float((rs >> 8) % 1000) / 1000.0
					var gp := center + offset + Vector2(cos(uy * TAU), sin(uy * TAU)) * (sqrt(ux) * (soil - 3.0))
					var col2 := SOIL_DARK if (rs & 1) == 0 else SOIL_LIGHT
					draw_rect(Rect2(Vector2(floor(gp.x), floor(gp.y)), Vector2(2, 2)),
						_shade(col2, tint, alpha_mul, grade))
			# 树不再补落地阴影：俯视角的树冠就是「地面往上看到的那个面」，
			# 冠下与地面的接缝看不见。以前那圈压扁的椭圆只在侧视立牌上成立，
			# 放在俯视图上反而把树压成一张平贴（2026-12-01 用户两次反馈）。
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
		# 路标：4 张 32×64 木牌按 shape 下标轮换。
		# **1:1 原尺寸**（硬红线：贴图 1 像素 = 1 屏幕像素，绝不缩放），
		# 落点 = 底边对齐 shape 底边、水平居中 —— 牌底那根柱子就踩在 shape 的地面线上。
		# shape 本身只有 16×32（碰撞口子），贴图 32 宽会向两侧各溢出 8px、
		# 向上长 32px，这是故意的：路标是一人高的立牌（主角一帧也是 32×64）。
		if label.find("路标") >= 0:
			var stex := AssetDraw.sign_tex(si)
			if stex != null:
				var tc := _scene_tex_color(tint, alpha_mul, grade)
				var ssize := stex.get_size()
				var spos := Vector2(rect.get_center().x - ssize.x * 0.5, rect.end.y - ssize.y)
				draw_texture_rect(stex, Rect2(spos + offset, ssize), false, tc)
				if label != "" and offset == Vector2.ZERO:
					_draw_label(label, spos + offset + Vector2(ssize.x + 3, 12), c)
				return
		var tex := _prop_tex(frame.id, label, 0.0)
		if tex != null:
			var tc := _scene_tex_color(tint, alpha_mul, grade)
			draw_texture_rect(tex, Rect2(rect.position + offset, rect.size), false, tc)
		else:
			draw_rect(Rect2(rect.position + offset, rect.size), c, true)
		if label != "" and offset == Vector2.ZERO:
			_draw_label(label, rect.position + offset + Vector2(3, 10), c)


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


## 树/井贴图落点。
## 井（贴地圆盘）：底边对齐圆的底边，宽度 = 直径。
## 树（立着的）：**以圆心为中心**。俯视角的树冠会盖到环道外面去（2026-12-01 用户：
## 「树冠一定会覆盖到道路之上」），它的半径远大于中间那块土，再用「底边对齐圆底」
## 会把整棵树往上顶一个半径；居中之后冠心正好落在环岛圆心。
## 树专用：贴图原尺寸、水平居中于圆心、**底边压在圆心**上。
## 不按 radius 缩放：radius 现在只负责土床和遮挡半径，贴图本身 1:1 画，
## 才不会出现「304 的图被拉到 2×152=304 但宽高比被改」这种变形。
static func _prop_box_tex(center: Vector2, tex: Texture2D) -> Rect2:
	var ts := tex.get_size()
	return Rect2(center.x - ts.x * 0.5, center.y - ts.y, ts.x, ts.y)


static func _prop_box(center: Vector2, rad: float, tex: Texture2D,
		standing: bool = false) -> Rect2:
	var ts := tex.get_size()
	if ts.x <= 0.0 or ts.y <= 0.0:
		return Rect2(center - Vector2(rad, rad), Vector2(rad * 2.0, rad * 2.0))
	var h := rad * 2.0
	var w := h * ts.x / ts.y
	if standing:
		return Rect2(center - Vector2(w, h) * 0.5, Vector2(w, h))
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


## 玩家是否站在这栋房子的**室内**。
## 与时间轴无关、精确判定、不做 alpha 渐变 —— 用户 2026-11-21 拍板（house-spec §4.8.4）。
##
## 判据（2026-11-30 修 bug，用户反馈「站在房屋外侧四角、没进屋却触发室内镜头」）：
##   玩家所在**格**必须是这栋房的室内格或门洞格，由 HouseShape.grid_of() 的
##   '#'墙 / '.'室内 / 'D'房门 / 'G'院门 分类**现算**，而**不是**「落在 wings 包围盒里」。
##   旧写法用 `Rect2(wings).has_point()`：wings 矩形的四个角按 grid_of() 既不是墙也不是
##   室内（'#' 只认「四邻有室内格」，墙角格只有对角邻居在室内），于是那 4 个角格是空地，
##   站在房子外侧的角上照样算「在屋里」⇒ 黑幕 + 相机夹 lot 全被误触发。
##   探针 lab/_interior_ring_probe.gd 实测：19 栋在场 × 97 个矩形内空地，93 个（全是角格）
##   在旧判据下 is_interior()==true。
##
## 天井（四合院）：被墙四面围死、从地皮外沿走不进来的空地在 grid 里是 ' ' 而不是 '.'
## （grid_of 只给 wings 内部打 '.'），所以单看字符会把天井判成室外；用户口径是
## 「这一栋独立地图」⇒ 天井算室内。判定用「能不能从地皮外沿走过来」：走过来的是院子
## （室外），走不过来的是天井（室内）。墙角缺口不是「走不过来」——它贴着地皮边界或
## 敞着两个方向，BFS 一定走得到 ⇒ 仍然是室外，与本次修 bug 不冲突。
##
## 必须拿当前帧的数据现算，不能缓存「进屋了」布尔（同一位置换帧后 wings 会变）。
## 缓存的只是**这栋房自己的格集合**（与 HouseShape.wall_render_cells() 同一套 key：
## 房子 id + 封墙态），房子几何与玩家位置无关，换帧自然不会串味。
var _inside_cells := {}
## 室内视图口径的格集合（= _inside_cells − 户外房间区），见 _interior_cells_of()。
var _interior_cells := {}


func _player_inside(data: Dictionary, hpos: Vector2) -> bool:
	var cells := _inside_cells_of(data)
	if cells.is_empty():
		return false
	var c := Vector2i(
		int(floor((player_pos.x - hpos.x) / HouseShape.TILE)),
		int(floor((player_pos.y - hpos.y) / HouseShape.TILE)))
	return cells.has(c)


## 这栋房「算室内」的格子集合（lot 绝对格坐标）。只算一次，之后按 key 复用。
func _inside_cells_of(data: Dictionary) -> Dictionary:
	var key := "%s|%d" % [String(data.get("id", "")), HouseShape.sealed_cells(data).size()]
	if _inside_cells.has(key):
		return _inside_cells[key]
	var cells := _build_inside_cells(data)
	_inside_cells[key] = cells
	return cells


## 户外房间 = 不进屋的房间区：天井 / 院子 / 操场（色键 yard、field），以及名字带「廊」的
## 连廊 / 凹廊 / 走廊 —— `hall` 色键既用于堂屋也用于连廊，只能靠名字区分。
static func _is_open_room(r: Dictionary) -> bool:
	if _is_outdoor_key(String(r.get("color_key", ""))):
		return true
	# 只认「露天」的廊：连廊（沿院墙一圈）、凹廊（凹进去的过廊）。
	# **走廊不算** —— 学校 [17,1,19,8] 那道走廊夹在教室一/教室二之间，是有屋顶的室内
	# 过道；旧口径按「名字含廊」一刀切，把它也判成户外 ⇒ 走过去是户外、推开教室门
	# 立刻变室内 ⇒ 学校内部每道房门都触发一次镜头缩放（2026-12-01 用户实测报的 bug）。
	var nm := String(r.get("name", ""))
	return nm.contains("连廊") or nm.contains("凹廊")


## 室内视图口径（`interior_house` / 黑幕 / 相机夹取）：老口径的室内格 − 所有户外房间区的格
## − 门洞 / 院门格（'D' / 'G'）。
## 连廊 / 凹廊 / 天井 / 院子 / 操场据此一律算户外；拆墙格与门洞本来就不在老集合里，
## 「可走却判户外」的洞不会再被两侧室内夹成一道来回翻转的窄缝（天井鬼畜的根因）。
func _interior_cells_of(data: Dictionary) -> Dictionary:
	var key := "zone|%s|%d" % [String(data.get("id", "")), HouseShape.sealed_cells(data).size()]
	if _interior_cells.has(key):
		return _interior_cells[key]
	var out := _inside_cells_of(data).duplicate()
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var lx0 := int(lot[0])
	var ly0 := int(lot[1])
	# 户外格（天井 / 院子 / 操场：色键 yard、field）：这一段既要从室内集合里剔掉，
	# 也是下面判「这道门是不是通向户外」的依据。
	var outdoor := {}
	for r in HouseShape.room_rects(data, Vector2.ZERO):
		var room: Dictionary = r
		if not _is_open_room(room):
			continue
		var rr: Rect2 = room["rect"]
		var x0 := int(round(rr.position.x / HouseShape.TILE))
		var y0 := int(round(rr.position.y / HouseShape.TILE))
		var x1 := int(round((rr.position.x + rr.size.x) / HouseShape.TILE)) - 1
		var y1 := int(round((rr.position.y + rr.size.y) / HouseShape.TILE)) - 1
		var solid := _is_outdoor_key(String(room.get("color_key", "")))
		for j in range(y0, y1 + 1):
			for i in range(x0, x1 + 1):
				var c := Vector2i(lx0 + i, ly0 + j)
				out.erase(c)
				# 只有 yard / field 算「真户外」；连廊 / 走廊（色键 hall）仍按室内看，
				# 否则教室里那道门会因为贴着连廊被判成户外。
				if solid:
					outdoor[c] = true
	# 通向户外的门格（'D' 门洞 / 'G' 院门）不算室内视图：门是室内外之间的过渡格，
	# 站上去既不是「进了屋」也不是「在屋外」。学校大门 D(18,18) 正对着操场（field），
	# 旧口径把大门判成室内 ⇒ 一踏上门格就缩放 + 落黑幕，门外却是户外操场
	# （2026-12-01 用户实测报的 bug）。**门两侧都是室内**的门（四合院翼角那几道 D）
	# 仍是室内，站上去照样进屋；跨过门口的过渡格、踏进内侧房间格 ⇒ 立刻进室内。
	var grid: Array = HouseShape.grid_of(data)
	var dirs := [Vector2i(0, -1), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(1, 0)]
	for j in grid.size():
		var line := String(grid[j])
		for i in line.length():
			var ch := line[i]
			if ch != "D" and ch != "G":
				continue
			var cell := Vector2i(lx0 + i, ly0 + j)
			for d in dirs:
				var dd: Vector2i = d
				if outdoor.has(cell + dd):
					out.erase(cell)
					break
	_interior_cells[key] = out
	return out


## 玩家所在格算不算「在屋里」（严格口径：户外房间不算）。
func _player_in_room(data: Dictionary, hpos: Vector2) -> bool:
	var cells := _interior_cells_of(data)
	if cells.is_empty():
		return false
	var c := Vector2i(
		int(floor((player_pos.x - hpos.x) / HouseShape.TILE)),
		int(floor((player_pos.y - hpos.y) / HouseShape.TILE)))
	return cells.has(c)


## '.' 室内 / 'D' 房门 / 'G' 院门 = 室内；'#' = 墙；' ' = 空地 —— 其中从地皮外沿
## 走不进来的空地被墙围死（天井），也算室内。
##
## ⚠️ 这是「掀不掀屋顶」的口径（`_draw_roof` / `_player_in_roof_apron` 用），**不是**室内视图口径。
## 室内视图要看 `_interior_cells_of()`（户外房间区还要再剔一遍）。
func _build_inside_cells(data: Dictionary) -> Dictionary:
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var lx0 := int(lot[0])
	var ly0 := int(lot[1])
	var grid: Array = HouseShape.grid_of(data)
	var h := grid.size()
	var w := 0
	for row in grid:
		w = maxi(w, String(row).length())
	var out := {}
	for j in h:
		var line := String(grid[j])
		for i in line.length():
			var ch := line[i]
			if ch == "." or ch == "D" or ch == "G":
				out[Vector2i(lx0 + i, ly0 + j)] = true
	# 从地皮外沿往里走（只走 ' ' 空地；'#' 墙、'.'室内、'D' 房门、'G' 院门 全部当墙挡住）。
	# 走不到的空地 = 被墙围死 = 天井 ⇒ 加进室内。
	#
	# 2026-11-30 修正：旧实现把 'D'/'G' 当可通行，于是**院门一开，天井就从院外走得到了**，
	# 天井被判成户外 ⇒ 玩家在天井里走一步就室内/户外翻转一次，画面抽搐。
	# 天井的口径是「被墙围出来的空院」，与「门通不通」无关，所以 BFS 必须把门格也挡掉。
	var seen := {}
	var queue: Array = []
	for j in h:
		for i in w:
			if (i == 0 or j == 0 or i == w - 1 or j == h - 1) and _ch_of(grid, i, j) == " ":
				var c0 := Vector2i(i, j)
				if not seen.has(c0):
					seen[c0] = true
					queue.append(c0)
	while not queue.is_empty():
		var c: Vector2i = queue.pop_back()
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = c + d
			if n.x < 0 or n.y < 0 or n.x >= w or n.y >= h:
				continue
			if seen.has(n) or _ch_of(grid, n.x, n.y) != " ":
				continue
			seen[n] = true
			queue.append(n)
	for j in h:
		for i in w:
			if _ch_of(grid, i, j) != " ":
				continue
			if seen.has(Vector2i(i, j)):
				continue
			out[Vector2i(lx0 + i, ly0 + j)] = true      # 天井
	return out


## grid 是 lot 范围的字符网格，行列下标从 0 起（与 grid_of 的行号一致）。
func _ch_of(grid: Array, i: int, j: int) -> String:
	if j < 0 or j >= grid.size():
		return "?"
	var line := String(grid[j])
	if i < 0 or i >= line.length():
		return "?"
	return line[i]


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
	# 残屋（lu_a3）本来就没有屋顶：站在外面看也不该盖一块屋顶板上去。
	# 它同时是不触发室内视图的那栋（见 refresh_interior），两处口径必须一致。
	if HouseShape.is_roofless(data):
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
	# 调试用的名字浮字：正式包里一律不画（室内 offset 恒为 0，会把家具/房屋名糊在画面上）
	if not SHOW_DEBUG_LABELS:
		return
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
	# 脚下接触阴影：与主角同一套观感（压扁椭圆），必须先画——画在身体之后会把脚背压暗。
	# alpha 跟 alpha_mul 走，虚化/淡出时才不会留下一块实心黑。
	draw_set_transform(p + offset + Vector2(0.0, 3.0), 0.0, Vector2(1.0, 0.42))
	draw_circle(Vector2.ZERO, 13.0, Color(0.0, 0.0, 0.0, 0.26 * alpha_mul))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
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

# ── 室内视图（用户 2026-11-29，lead 二次更正定案）────────────────────────────
#
# 口径：「进入房子后，外界的内容是要黑掉的」，而且不是压暗，是**只看得见这一栋**。
# 做法：坐标 1:1 不变（玩家世界坐标一个像素都不动），整帧照常画完之后，在上面叠一层
# **不透明纯黑**，只挖出当前这栋的**屋体（wings）**。屋里亮度不变，屋外一律看不见
# ——院子、邻居、树、路、门外的 NPC 全被盖住，不用逐类判断「要不要画」。
#
# 触发只认 _player_inside()（= 玩家所在格的 grid_of 分类：'.'室内 / 'D'房门 / 'G'院门 /
# 被墙围死的天井；2026-11-30 起不是 wings 矩形），和「屋顶让开」同一口径：
#   · 站在院子里（lot 内、屋体外的空地）＝室外，不切室内视图；
#   · 站在房屋外侧四角（wings 矩形的角格，本质是空地）＝室外 —— 旧判据在这里是错的；
#   · 四合院天井（被墙围死、走不进来）＝室内；
#   · 走出门口 ⇒ 下一帧自动回外部视图；
#   · 相邻两栋 lot 重叠时只认第一栋真正站进去的。
#
# 另外两件事不在本文件里（但都由这一份状态驱动）：
#   · 相机夹在该栋 lot 内 ⇒ camera_rig.gd 的 _sync_interior_limit() 每帧从这里现读
#     is_interior() / interior_lot_rect()（与它读 frame/year_tint 是同一套只读取值方式）；
#   · 室内推时间轴 = 留在室内、坐标一像素不动（main.gd 的 _step_time() 只做「别被吸附走」）；
#     切到的那一帧这栋房子不存在时，本文件的 refresh_interior() 自然找不到屋体 ⇒
#     interior_house 置空 ⇒ 相机放开 + 遮罩淡出 = 自动退回外部地图（落点就是同一坐标）。
#   本文件只负责「知道自己在不在室内」+ 画遮罩。
#
# 转场：_iv_alpha 从 _iv_from 线性走到目标，INTERIOR_FADE_TIME(0.15s，60fps 约 9 帧) 走完；
# 同时叠一层 0→1→0 的全屏黑幕，把相机的「居中」瞬移藏起来。
# 只有还在过渡时才 queue_redraw()，站定后不再重绘（与 set_player_state 的等值判断同一哲学）。

## 每帧推进转场。player_pos / frame 由 main.gd 灌进来，这里只读。
func _process(delta: float) -> void:
	if frame == null:
		return
	if _iv_dirty:
		refresh_interior()
	if _iv_fading or not is_equal_approx(_iv_alpha, _iv_target):
		step_interior_fade(delta)


## 重算「现在在哪栋屋子里」。逐帧现算，不缓存布尔（wings 随帧变，house-spec §4.8.4）。
func refresh_interior() -> void:
	_iv_dirty = false
	var hole := Rect2()
	var who := ""
	var at := Vector2.ZERO
	if frame != null:
		for sd in frame.shapes:
			if String(sd.get("type", "")) != "house":
				continue
			var sid := String(sd.get("id", ""))
			var data := HouseShape.house(sid)
			if data.is_empty():
				continue
			# 残屋（lu_a3：只剩断墙与墙基）没有室内 ⇒ 走进占地也不进室内视图、不落黑幕。
			# 墙照旧挡人（solid_rects 不变，见 house_shape.gd 的 D1 约束）。
			if HouseShape.is_roofless(data):
				continue
			var sp: Array = sd.get("pos", [0, 0])
			var hpos := Vector2(float(sp[0]), float(sp[1]))
			# 严格口径：只认「室内房间」的格。连廊 / 凹廊 / 天井 / 院子 / 操场算户外，
			# 站进去不进屋、不落黑幕、不夹相机（房顶照旧被掀，见 _draw_roof 的 _player_inside）。
			if _player_in_room(data, hpos):
				hole = _interior_hole_rect(data, hpos)
				who = sid
				at = hpos
				break
	if hole.size != Vector2.ZERO:
		_iv_hole = hole     # 进屋那一刻取定：出门淡出期间洞口不许跳位
		interior_house = who
		interior_pos = at
	else:
		interior_house = ""
	# ⚠️ 只有「目标真的变了」才重启转场：_iv_dirty 在走路时每帧都置（看的是玩家坐标），
	# 每帧重启的话 _iv_t 永远回 0，淡入淡出根本走不完。
	var nt := interior_alpha if hole.size != Vector2.ZERO else 0.0
	if not is_equal_approx(nt, _iv_target):
		_iv_from = _iv_alpha
		_iv_t = 0.0
		_iv_fading = true
	_iv_target = nt


## 把不透明度朝目标推进一步（独立成函数：转场帧数可以在测试里直接步进）。
func step_interior_fade(delta: float) -> void:
	if not _iv_fading:
		_iv_from = _iv_alpha
		_iv_t = 0.0
		_iv_fading = true
	_iv_t = minf(1.0, _iv_t + delta / INTERIOR_FADE_TIME)
	_iv_alpha = lerpf(_iv_from, _iv_target, _iv_t)
	# 黑幕用 pow(...,0.33)：上升段十几毫秒就压到 0.6 以上，把镜头「居中」的瞬移盖住。
	_iv_curtain = pow(sin(_iv_t * PI), 0.33)
	if _iv_t >= 1.0:
		_iv_fading = false
		_iv_curtain = 0.0
		_iv_alpha = _iv_target
	queue_redraw()


## 是否处于室内视图（相机 / 时间轴 / HUD 都用这一个判据，别各判各的）。
func is_interior() -> bool:
	return interior_house != ""


## 室内取景框（相机夹取 + 自动缩放的**唯一**口径）：`_interior_cells_of()` 的包围盒，
## 四周各留 INTERIOR_FRAME_PAD。
##
## ⚠️ 不是 lot：学校地皮 38×30 把南边 36×10 的**操场**也圈在里面，按 lot 取景 ⇒ 缩放按
## 「地皮」算（z≈0.66）、镜头中心被操场拽到南边，而操场明明是户外（2026-12-01 用户实测）。
## 改成只框室内房间后，学校 36×17 的屋体在 1280×720 里本来就塞得下 ⇒ 不再缩放。
## 不在室内时返回空 Rect2（相机放开）。
func interior_lot_rect() -> Rect2:
	if interior_house == "":
		return Rect2()
	var data := HouseShape.house(interior_house)
	if data.is_empty():
		return Rect2()
	return _interior_frame_rect(data, interior_pos)


## 取景框留边（世界像素，2 格）：与 `camera_rig.gd` 的 INTERIOR_ZOOM_MARGIN 同值同口径，
## 让「夹取边界」和「缩放要留的黑边」是同一圈距离，不会出现框贴着墙、镜头却已到边的情况。
const INTERIOR_FRAME_PAD := 64.0


## 室内格的包围盒 → 世界矩形（+ PAD）。玩家在屋里时相机就夹在这个矩形里。
func _interior_frame_rect(data: Dictionary, hpos: Vector2) -> Rect2:
	var cells := _interior_cells_of(data)
	if cells.is_empty():
		return Rect2()
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var lx0 := int(lot[0])
	var ly0 := int(lot[1])
	var x0 := 1 << 30
	var y0 := 1 << 30
	var x1 := -(1 << 30)
	var y1 := -(1 << 30)
	for c in cells.keys():
		var cc: Vector2i = c
		x0 = mini(x0, cc.x)
		y0 = mini(y0, cc.y)
		x1 = maxi(x1, cc.x)
		y1 = maxi(y1, cc.y)
	var r := Rect2(
		hpos + Vector2(x0 - lx0, y0 - ly0) * HouseShape.TILE,
		Vector2(x1 - x0 + 1, y1 - y0 + 1) * HouseShape.TILE)
	r = r.grow(INTERIOR_FRAME_PAD)
	return _clip_off_outdoor(r, data, hpos)


## 留白（PAD）不许铺进户外房间：学校大门那圈留白往下 64px 正好压进操场第一排，
## 取景框会把操场边带上（用户口径：学校缩放时应该完全不管操场）。只在户外房间压到
## 框的**边**上时把那条边收回到房间边上；整个被室内包住的（四合院天井）不动 ——
## 矩形框没法挖洞，那是取景框的固有限制，不是户外区在起作用。
func _clip_off_outdoor(r: Rect2, data: Dictionary, hpos: Vector2) -> Rect2:
	for room_v in HouseShape.room_rects(data, hpos):
		var room: Dictionary = room_v
		if not _is_outdoor_key(String(room.get("color_key", ""))):
			continue
		var o: Rect2 = room["rect"]
		if o.size.x <= 0.0 or o.size.y <= 0.0 or r.encloses(o):
			continue
		var inter := r.intersection(o)
		if inter.size.x <= 0.0 or inter.size.y <= 0.0:
			continue
		if inter.size.x < inter.size.y:
			# 压到左右边：收 x
			if o.position.x + o.size.x * 0.5 > r.position.x + r.size.x * 0.5:
				r.size.x = o.position.x - r.position.x
			else:
				var nx: float = o.position.x + o.size.x
				r.size.x += r.position.x - nx
				r.position.x = nx
		else:
			# 压到上下边：收 y
			if o.position.y + o.size.y * 0.5 > r.position.y + r.size.y * 0.5:
				r.size.y = o.position.y - r.position.y
			else:
				var ny: float = o.position.y + o.size.y
				r.size.y += r.position.y - ny
				r.position.y = ny
		if r.size.x <= 0.0 or r.size.y <= 0.0:
			return r.grow(INTERIOR_FRAME_PAD)
	return r


## 挖空矩形 = 屋体（wings 的并集），北沿再抬一个 EXTRUDE。
## 为什么要抬：墙顶面与美术 base 图「墙高那一格」都画在 hpos.y − EXTRUDE
## （见 _draw_house_base / _draw_roof），挖空区北沿压在 hpos.y 会把墙顶削掉。
## 为什么用 wings 而不是 lot：lot 里是院子，院子是室外 —— 用户要的是「只看见这一栋房子」。
func _interior_hole_rect(data: Dictionary, hpos: Vector2) -> Rect2:
	var out := Rect2()
	var first := true
	for w in data.get("wings", []):
		var r := Rect2(hpos + Vector2(float(w[0]), float(w[1])) * HouseShape.TILE,
			Vector2(float(w[2]), float(w[3])) * HouseShape.TILE)
		if first:
			out = r
			first = false
		else:
			out = out.merge(r)
	if first:
		return Rect2()
	return Rect2(out.position - Vector2(0.0, EXTRUDE),
		out.size + Vector2(0.0, EXTRUDE))


## 画室内视图遮罩：挖空区外 INTERIOR_STEPS 圈由浅到纯黑，再外面一律 alpha=1 的纯黑。
## 每一圈 = 外扩矩形减内扩矩形的「回」字形（4 条 rect 互不重叠 ⇒ alpha 不叠加）。
func _draw_interior_view() -> void:
	if _iv_alpha <= 0.002 or _iv_hole.size == Vector2.ZERO:
		return
	var step_w := INTERIOR_FEATHER / float(INTERIOR_STEPS)
	for k in range(1, INTERIOR_STEPS + 1):
		var inner := _iv_hole.grow(step_w * float(k - 1))
		var outer := _iv_hole.grow(step_w * float(k))
		var a := _iv_alpha * float(k) / float(INTERIOR_STEPS)
		_iv_band(inner, outer, Color(0.0, 0.0, 0.0, a))
	# 屋外：柔化圈以外一律纯黑（往外画 INTERIOR_MARGIN，足够盖住视口 + 相机滑出地图那截）
	var far := _iv_hole.grow(INTERIOR_FEATHER + INTERIOR_MARGIN)
	_iv_band(_iv_hole.grow(INTERIOR_FEATHER), far, Color(0.0, 0.0, 0.0, _iv_alpha))
	# 转场黑幕：连屋体一起盖住（0→1→0），只在转场那 0.15s 里有值。
	if _iv_curtain > 0.002:
		draw_rect(Rect2(-Vector2(INTERIOR_MARGIN, INTERIOR_MARGIN),
			size + Vector2(INTERIOR_MARGIN, INTERIOR_MARGIN) * 2.0),
			Color(0.0, 0.0, 0.0, _iv_curtain))


## 填「outer 减 inner」这一圈（上下两条整宽 + 左右两条夹在上下之间），4 个 draw_rect。
func _iv_band(inner: Rect2, outer: Rect2, col: Color) -> void:
	# 上
	draw_rect(Rect2(outer.position,
		Vector2(outer.size.x, inner.position.y - outer.position.y)), col)
	# 下
	draw_rect(Rect2(Vector2(outer.position.x, inner.end.y),
		Vector2(outer.size.x, outer.end.y - inner.end.y)), col)
	# 左
	draw_rect(Rect2(Vector2(outer.position.x, inner.position.y),
		Vector2(inner.position.x - outer.position.x, inner.size.y)), col)
	# 右
	draw_rect(Rect2(Vector2(inner.end.x, inner.position.y),
		Vector2(outer.end.x - inner.end.x, inner.size.y)), col)