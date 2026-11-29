extends Node2D

## 镜头：空间轴跟随玩家，时间轴锁定。
##
## 用法：把世界层（WorldView + Player）作为本节点的子节点。
## 移动本节点 = 移动镜头；HUD 不放在这里，固定在屏幕上。
##
## 关键设计：
##   - 世界尺寸来自 frames.json 的 world.width/height。地图没视口大时
##     offset 被 clamp 到 (0,0)，镜头锁死 —— 现有 640×360 灰盒行为不变。
##   - 空间轴：把玩家放在屏幕中心，offset 限制在 [0, world_size - viewport]，
##     所以地图边缘不会露出空白。
##   - **字幕带约束（2026-11-27 R1a）**：底部字幕框会盖住站在地图最南沿的玩家，
##     所以 offset.y 还有一条由「玩家不能在字幕带里」决定的下界，**优先级高于
##     「相机不超出地图」**——相机允许滑出地图南沿，露出的那条由本节点自己
##     用地图底色 + 地面瓦片续上（见 _draw / _sync_backdrop），不会出现黑边。
##   - 时间轴：进入那一刻冻结 offset，推帧时镜头完全不动（HANDOFF §2.4）。
##   - 像素对齐（floor）防止亚像素采样让像素画闪烁。

const VIEWPORT := Vector2(1280, 720)
const FOLLOW := 9.0          # 跟随平滑速度，越大越紧跟；0.13s 内基本到位

const AssetDraw = preload("res://scripts/asset_draw.gd")

## 玩家身体框（与 player.gd / world_view.gd 同源）：精灵一帧 32×64、脚底对齐
## position.y + RADIUS(14) ⇒ 身体下沿 = 角色中心 y + 14、上沿 = y - 50。
const FOOT_Y := 14.0

## 字幕带上沿（屏幕 y，1280×720）。
## hud.gd:_draw_hotspot() 的检视文字框：y = size.y - 34*UI - h，
##   h = pad*2 + line_h*(1 + 行数)，pad = 8*UI、line_h = 13*UI、UI = 2
##   ⇒ y = 720 - 68 - (58 + 26*行数) ⇒ 1 行 568 / 2 行 542 / 3 行 516 / 4 行 490。
## 现有全部 54 条检视文字（含 clue 家具自动生成的）按 1280 宽折行后的分布是
## 1 行 ×47 / 2 行 ×6 / 3 行 ×1（a5「文件柜」）⇒ 最坏上沿 516。
## ⚠️ 以后若检视文字变长（折行 ≥ 4），_mdtest/camera_band_check.gd 的
##    C1_BAND_CONST_NOT_OPTIMISTIC 会红；届时把 516 改小 —— 它是「最坏情况」
##    的实测快照，不是拍脑袋的距离。
const BAND_TOP := 516.0
## 再留 4px 余量：脚底最高只能到 512（任务书 §5 C1 的 -4px）。
const SAFE_BOTTOM := BAND_TOP - 4.0

## ── 室内视图（2026-11-29）────────────────────────────────────
## 玩家在某栋房子屋体里时，镜头夹在**这一栋的 lot 内**（interior_limit 非空才生效）。
## lot 比视口小 ⇒ 这一栋居中显示、四周纯黑（由 WorldView 的遮罩负责画黑）；
## lot 比视口大 ⇒ 在 lot 内正常滑动。
##
## ⚠️ 放大档只给用户对比用，**默认必须是 1.0**：「1 格 = 32 屏幕像素」是项目底线，
##    2× 会变成 1 格 = 64px 并和外部视图的像素密度不一致。
const INTERIOR_ZOOM := 1.0

var interior_limit := Rect2()   # 空 Rect2 = 户外（行为与加入室内视图之前逐字相同）

var world_size := Vector2(1280, 720)
var offset := Vector2.ZERO          # 当前镜头偏移（世界坐标）
var frozen_offset := Vector2.ZERO   # 进入时间轴时冻结的视野
var time_mode := false
var target_pos := Vector2.ZERO      # 玩家世界坐标

# ── 落位过渡（2026-11-29 cam-settle）──────────────────────────────
## 问题：屋内切帧（1976 磨坊 → 2001 …lot 变了）或进屋/出屋时，`_clamp()` 的输入没变、
## 但夹取矩形变了 ⇒ offset 被**直接搬到另一个值** ⇒ 整屏平移，而玩家世界坐标一格没动。
## 观感 = 「主角瞬移」，和本作「位置不动、时间在动」的核心表达正面冲突。
##
## 修法：检测到那两种变化的**同一帧**，offset **逐位保持**切之前那一帧的值（画面纹丝不动、
## 玩家屏幕坐标零位移），再用 SETTLE_SEC 缓动到「这一栋整体显现」的常规夹取位置
## （`_clamp(player_centered)`）。起点**不是** `player_centered`：屋内切帧根本没有黑幕
## （`world_view.gd:1614` 的 `nt := interior_alpha if hole.size != Vector2.ZERO else 0.0`
## —— 屋里到屋里 `nt` 不变、不重启转场，`_iv_curtain` 恒 0，`INTERIOR_FADE_TIME` 只盖进屋/出屋），
## 所以切帧那一帧任何位移都是裸的，必须为零。
## 过渡期间不再调用 `_clamp_offset()`（否则又被搬回瞬时值），只 `_sync_backdrop()` + `_apply()`。
##
## ⚠️ 这是**体验参数**：只调这两个数，别的地方不用动（0.45s ≈ 27 帧 @60fps，
##    够看清「房子整体显现」，又短到不打断「切帧」的干脆感）。
const SETTLE_SEC := 0.45

## 落差（曼哈顿）小于这么多 px 就不进过渡：省掉一次看不出东西的 0.45s。
## 典型来源：market 的 a4→a5 两帧 lot 完全相同（1344×896@(2464,320)），落差恒 0。
const SETTLE_MIN_PX := 3.0

## < 0 = 非过渡态（走原有逻辑，逐字未变）；[0, SETTLE_SEC) = 过渡中；到点收尾并归 -1。
var settle_t := -1.0
var settle_from := Vector2.ZERO   # 起点 = 切之前那一帧已经应用的 offset（逐位不变）
var settle_to := Vector2.ZERO     # 这一栋整体显现的常规位置（= _clamp(player_centered)）

var _settle_anchor := Vector2.ZERO  # 进入过渡时的 target_pos（玩家自己走 >1px 就取消过渡）
var _settle_fresh := false          # 进入过渡的那一帧：offset 保持切前的值，不步进
var _last_frame_id := ""            # 上一帧看到的 WorldView.frame.id（自己检测切帧，Main 不通知）
var _frame_id_known := false

# ── 露边补画（相机滑出地图南沿时用）────────────────────────────
var _bg_col := Color(0.16, 0.15, 0.12)
var _bg_tex: Texture2D = null
var _bg_mod := Color(1, 1, 1)
var _bg_key := ""


func setup_viewport(ws: Vector2) -> void:
	world_size = ws
	_clamp_offset()
	_apply()


func set_target(pos: Vector2) -> void:
	target_pos = pos


func set_time_mode(is_time: bool) -> void:
	if is_time and not time_mode:
		frozen_offset = offset   # 锁在切轴那一刻的视野
	time_mode = is_time


func _process(delta: float) -> void:
	# ① 落位过渡：自己检测「屋内切帧 / 进屋出屋」——WorldView 只读，Main 一个字不用改。
	_detect_settle()

	# ② 取消：过渡中玩家自己挪了 >1px ⇒ 玩家在走，镜头该跟着走，立刻交回常规跟随。
	if settle_t >= 0.0 and target_pos.distance_to(_settle_anchor) > 1.0:
		settle_t = -1.0
		_settle_fresh = false

	# ③ 过渡态：offset 由 settle_from → settle_to 缓动，**不调 _clamp_offset()**。
	if settle_t >= 0.0:
		if _settle_fresh:
			# 进入过渡的那一帧：offset 原样保持切之前那一帧的值（= settle_from），画面不动。
			_settle_fresh = false
			offset = settle_from
		else:
			settle_t += delta
			var k := clampf(settle_t / SETTLE_SEC, 0.0, 1.0)
			var e := k * k * (3.0 - 2.0 * k)      # smoothstep
			offset = settle_from.lerp(settle_to, e)
			if k >= 1.0:
				# 收尾：落定在常规位置，交回下面的常规逻辑。
				offset = settle_to
				settle_t = -1.0
				# 时间轴里冻结值也跟着落定，否则下一次 _process 又跳回旧冻结值。
				if time_mode:
					frozen_offset = settle_to
		_sync_backdrop()
		_apply()
		return

	# ── 常规逻辑：以下每一行都与加入落位过渡之前**逐字等价** ──────────────
	var target: Vector2
	if time_mode:
		target = frozen_offset
	else:
		target = _edge_ease(target_pos - VIEWPORT * 0.5)

	var t := clampf(delta * FOLLOW, 0.0, 1.0)
	offset = offset.lerp(target, t)
	_clamp_offset()
	_sync_backdrop()
	_sync_interior_limit()
	_apply()


## 落位过渡的触发检测（只读 WorldView，不改它一个字）：
##   ① interior_limit 变化（进屋 / 出屋）；
##   ② WorldView.frame.id 变化 且 当前在室内（屋内切帧；lot 可能变了，也可能没变）。
## 两者都只在**进入过渡的那一帧**把起点钉住 = 切之前那一帧已经应用的 `offset`，
## 于是切帧那一帧 `offset` 逐位不变、玩家屏幕坐标零位移（屋内切帧没有黑幕兜底，见文件头）。
## 落差（曼哈顿）< SETTLE_MIN_PX 直接不进过渡（`settle_t` 保持 -1，本次一帧都不缓动）；
## 注意这时新 lot 已经认下来了，后面的常规 `_clamp_offset()` 用的是新 lot —— 正确。
##
## 为什么进屋/出屋那一路直接在这里认下新 lot、而不等 `_sync_interior_limit()`：
## `settle_to` 要按**新的** lot 算；而 `_sync_interior_limit()` 顺带那次 `_clamp_offset()`
## 正是本任务要修掉的那次瞬移，过渡态里不许发生。两个入口现在走完全相同的起点与落差判定。
##
## 还有一帧的时序差要交代：子节点 `_process` 晚于父节点 Main，WorldView 的
## `refresh_interior()` 又晚于本节点的 `_process`，所以切帧那一帧读到的 `interior_house`
## 还是上一帧的房子（旧 lot）。下一帧 lot 真变了会再触发一次 —— 两次的 `settle_from`
## 都是同一个 `offset`（玩家没动、旧 lot 下也不夹取），观感上等于一次过渡，所以这里不做特殊处理。
func _detect_settle() -> void:
	var lim := _read_interior_limit()
	var fid := _read_frame_id()
	var limit_changed := lim != interior_limit
	var frame_changed := _frame_id_known and fid != _last_frame_id
	_frame_id_known = true
	_last_frame_id = fid
	if limit_changed:
		_adopt_interior_limit(lim)
	if not limit_changed and not (frame_changed and interior_limit.size.x > 0.0):
		return
	var centered := target_pos - VIEWPORT * 0.5   # 不夹取（lot 比视口小时允许为负）
	settle_from = offset                          # ★ 切之前那一帧已经应用的值，逐位不动
	settle_to = _clamp(centered)
	if absf(settle_to.x - settle_from.x) + absf(settle_to.y - settle_from.y) < SETTLE_MIN_PX:
		return                                    # 落差微不足道，不进过渡
	_settle_anchor = target_pos
	settle_t = 0.0
	_settle_fresh = true


## 靠近世界边界时的「让位」：越贴近边界，相机跟得越慢，玩家自然偏离画面中心。
## 这样从"玩家居中"过渡到"卡在边界"是渐变的，而不是走到某一点突然停住。
## 返回的是**软夹后**的偏移，仍然不会越出 [0, max_off]（不会露出地图外）。
const EDGE_SOFT := 128.0

func _edge_ease(v: Vector2) -> Vector2:
	var max_off := (world_size - VIEWPORT).max(Vector2.ZERO)
	return Vector2(_ease_axis(v.x, 0.0, max_off.x), _ease_axis(v.y, 0.0, max_off.y))


func _ease_axis(v: float, lo: float, hi: float) -> float:
	if hi <= lo:
		return lo
	var c := clampf(v, lo, hi)
	var dl := c - lo
	var dh := hi - c
	if dl < EDGE_SOFT and dl <= dh:
		var w := 1.0 - dl / EDGE_SOFT
		return lo + dl * (1.0 - 0.5 * w * w * (3.0 - 2.0 * w))
	if dh < EDGE_SOFT:
		var w2 := 1.0 - dh / EDGE_SOFT
		return hi - dh * (1.0 - 0.5 * w2 * w2 * (3.0 - 2.0 * w2))
	return c


## 世界边界夹取 + 字幕带下界。两件事的优先级：**玩家别进字幕带** > **相机不出地图**。
## 脚底屏幕 y = target_pos.y + FOOT_Y - offset.y，要求 ≤ SAFE_BOTTOM
##   ⇒ offset.y ≥ target_pos.y + FOOT_Y - SAFE_BOTTOM。
## 世界不够高、卡到南沿也满足不了时，宁可让相机滑出南沿（露边由 _draw 续底色）。
func _clamp(v: Vector2) -> Vector2:
	# 室内视图：夹的是「这一栋的 lot」，不夹世界（户外路径下面的代码逐字未变）。
	if interior_limit.size.x > 0.0 and interior_limit.size.y > 0.0:
		return _clamp_interior(v)
	var max_off := (world_size - VIEWPORT).max(Vector2.ZERO)
	var c := v.clamp(Vector2.ZERO, max_off)
	# 退化分支：世界高度 ≤ 视口高度时 max_off.y == 0，整幅地图一屏尽收，镜头本来
	# 就没有任何合法滑动余地（`_mdtest/camera_check.gd:33-39` 把这行为锁死了）。
	# 真实关卡的世界恒为 4800×3600（frames.json），永远走下面的正常分支。
	if max_off.y > 0.0:
		# 取 ceil：_apply() 用 -offset.floor() 做像素对齐，floor 会把有效偏移吃掉不到 1px，
		# 不补这一下，脚底会以不到 1px 的量越过安全线。
		# 再夹回世界内：宁可让玩家贴近字幕带，也绝不把镜头推到世界之外（会看到地图外的底色）
		c.y = clampf(maxf(c.y, ceilf(target_pos.y + FOOT_Y - SAFE_BOTTOM)), 0.0, max_off.y)
	return c


func _clamp_offset() -> void:
	offset = _clamp(offset)


## 室内夹取：可见世界矩形 = VIEWPORT / INTERIOR_ZOOM。
## 某一轴 lot 塞不下视口 ⇒ 该轴居中（`lo + size/2 - view/2`，允许为负：黑边）；
## 塞得下 ⇒ 正常 clamp 到 [lo, lo + size - view]。
func _clamp_interior(v: Vector2) -> Vector2:
	var view: Vector2 = VIEWPORT / INTERIOR_ZOOM
	var lo := interior_limit.position
	var sz := interior_limit.size
	var cx: float = lo.x + sz.x * 0.5 - view.x * 0.5
	if sz.x > view.x:
		cx = clampf(v.x, lo.x, lo.x + sz.x - view.x)
	var cy: float = lo.y + sz.y * 0.5 - view.y * 0.5
	if sz.y > view.y:
		cy = clampf(v.y, lo.y, lo.y + sz.y - view.y)
	return Vector2(cx, cy)


func _apply() -> void:
	# 放大档（INTERIOR_ZOOM ≠ 1）下屏幕坐标 = (世界 + position) * INTERIOR_ZOOM
	#   ⇒ position = -offset * INTERIOR_ZOOM（**不是** -offset —— 缩放会把位移一起放大，
	#   少乘一个 zoom 时屏幕会落到世界另一端，实测表现为「整屏一片地面色 + 屋子在画外」）。
	#   为了像素对齐，先把 offset*zoom 落到整数（它的逆正好让 offset 落在 1/zoom 网格上）。
	#   1.0 时走下面这条老路径（逐字未变）。
	if INTERIOR_ZOOM != 1.0 and interior_limit.size.x > 0.0:
		position = Vector2(
			-floorf(offset.x * INTERIOR_ZOOM),
			-floorf(offset.y * INTERIOR_ZOOM))
		return
	position = -offset.floor()


## 室内视图的开关：只从兄弟节点 WorldView **只读**取「在不在屋里 / 这一栋的 lot」，
## 与 _sync_backdrop() 同一套写法（不改 WorldView 一个字；world_view 才是判定的唯一主人）。
## 值真变了才重算一次 —— 户外时 interior_limit 保持空 Rect2，一切走原路径。
func _sync_interior_limit() -> void:
	var r := _read_interior_limit()
	if r == interior_limit:
		return
	_adopt_interior_limit(r)
	_clamp_offset()
	_apply()


## 只读取「当前这一栋的 lot」：不在室内 / 没有 WorldView ⇒ 空 Rect2（户外）。
func _read_interior_limit() -> Rect2:
	var wv := get_node_or_null("WorldView")
	if wv == null or not bool(wv.call("is_interior")):
		return Rect2()
	var lr: Variant = wv.call("interior_lot_rect")
	if lr is Rect2:
		return lr
	return Rect2()


## 只读取当前帧 id（切帧检测用；与 _sync_backdrop 同一套取法）。
func _read_frame_id() -> String:
	var wv := get_node_or_null("WorldView")
	if wv == null:
		return ""
	var f: Variant = wv.get("frame")
	if f == null:
		return ""
	return String(f.get("id"))


## 认下新的 lot（状态部分）。**不夹取**——调用方决定要不要 `_clamp_offset()`。
func _adopt_interior_limit(r: Rect2) -> void:
	interior_limit = r
	scale = Vector2(INTERIOR_ZOOM, INTERIOR_ZOOM) if r.size.x > 0.0 else Vector2.ONE


## 露边的底色/瓦片只在「帧 / 时间轴 / 年代色 / 世界尺寸」变化时重算，不每帧重绘。
## 数据来源是兄弟节点 WorldView 的当前帧（只读，不改它一个字）。
func _sync_backdrop() -> void:
	var wv := get_node_or_null("WorldView")
	var fid := ""
	var ground := Color(0.16, 0.15, 0.12)
	var yt := Color(1, 1, 1)
	if wv != null:
		var f: Variant = wv.get("frame")
		if f != null:
			fid = String(f.get("id"))
			var g: Variant = f.get("ground")
			if g is Color:
				ground = g
		var y: Variant = wv.get("year_tint")
		if y is Color:
			yt = y
	var key := "%s|%s|%s|%s" % [fid, str(time_mode), str(yt), str(world_size)]
	if key == _bg_key:
		return
	_bg_key = key
	_bg_tex = AssetDraw.ground_tex(fid) if fid != "" else null
	_bg_col = _grade_bg(ground, yt) if time_mode else ground
	_bg_mod = _grade_bg(Color(1, 1, 1), yt) if time_mode else Color(1, 1, 1)
	queue_redraw()


## 与 world_view.gd:_grade() 同式（时间轴去饱和 + 年代染色）。
## 相机只在画「露边」时用一次，保证露边和地图不是两种色调。
func _grade_bg(c: Color, yt: Color) -> Color:
	var l := c.get_luminance()
	var g := Color(l, l, l, c.a)
	return g.lerp(Color(l * yt.r, l * yt.g, l * yt.b, c.a), 0.5)


## 世界层之下的底：铺满「世界矩形 + 相机可能滑出去的那一段」。
## 坐标原点取世界原点 (0,0)，与 world_view 的 32px 平铺同相位 ⇒ 接缝看不见。
## 正常情况下 WorldView 完全盖住它，只有露边时露出来。
func _draw() -> void:
	var w := maxf(world_size.x, VIEWPORT.x)
	# 可见 y 最大到 offset.y + 720；offset.y ≤ world_size.y（见 _clamp 的上界推导），
	# 所以「世界高 + 一个视口」一定兜得住，尺寸不随镜头变，不用每帧重画。
	var h := maxf(world_size.y, VIEWPORT.y) + VIEWPORT.y
	draw_rect(Rect2(-VIEWPORT, Vector2(w, h) + VIEWPORT * 2.0), _bg_col, true)
	if _bg_tex != null:
		draw_texture_rect(_bg_tex, Rect2(0, 0, w, h), true, _bg_mod)