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
##   - **两条轴的取景中心不同（2026-11-30 camera-axis）**：
##       · 空间轴 = 房屋 / 地图（跟随玩家 + 夹取）；
##       · 时间轴 = **玩家**（屋内：0.25s 缓动到玩家正中，**不夹取**，允许越出 lot；
##         时间轴内切帧 / 推帧 offset 逐位不变）；回空间轴时以房屋为中心 0.45s 平移回去。
##     **户外**进/出时间轴与改前逐位相同（进冻结、出跟随），只改屋内这条路径。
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
## ⚠️ 倍率 1.0 = 1 格 32 屏幕像素，是项目底线；缩放**只往下**（0.55~1.0），
##    只给「一屏塞不下」的室内用，再小字和家具就糊了。
const INTERIOR_ZOOM := 1.0
## 2026-12-01 cam-zoom：室内按 lot 自动缩放
##   z = min(VIEWPORT.x / (lot_w + 2*MARGIN), VIEWPORT.y / (lot_h + 2*MARGIN))，夹 [MIN, 1.0]
## （MARGIN = 2 格 = 64px，四周各留这么宽的黑边）。
## lot 在 `VIEWPORT / z` 里塞得下 ⇒ `_clamp_interior` 自然居中 —— 这就是任务书要的
## 「缩放 < 1.0 时相机目标点 = 地皮中心」，玩家不会再把镜头带偏，不用另写 target。
##
## **只缩「一条边放得下、另一条边放不下」的房子**（学校 38×30、沈家 a4/a5、沈家 a3）：
##   · 两条边都放得下（其余全部小房子）本来就不用缩，保持 1.0 ⇒ 逐位同改前；
##   · 两条边都放不下（超市 42×28）保持 1.0 —— 那是「在屋里走动、镜头跟着」的既有体验，
##     而且 offset 被 `_mdtest/camera_axis_check.gd` 的 T5（时间轴取消）逐位锁死了，
##     一缩它 `_clamp` 就变「居中、对玩家位移不敏感」，T5 立刻红（见 docs/FEEDBACK-cam-zoom.md）。
const INTERIOR_ZOOM_MIN := 0.55
const INTERIOR_ZOOM_MARGIN := 64.0

var interior_limit := Rect2()   # 空 Rect2 = 户外（行为与加入室内视图之前逐字相同）
## 当前生效的室内倍率：过渡中逐帧变，落定 = `_zoom_target`；户外恒为 1.0。
var interior_zoom := INTERIOR_ZOOM
var _zoom_target := INTERIOR_ZOOM
var _zoom_from := INTERIOR_ZOOM
var _zoom_t := -1.0             # < 0 = 不在缩放过渡中

var world_size := Vector2(1280, 720)
var offset := Vector2.ZERO          # 当前镜头偏移（世界坐标）
var frozen_offset := Vector2.ZERO   # 时间轴的取景：屋内 = 玩家正中；户外 = 进入那一刻的 offset
var time_mode := false
var target_pos := Vector2.ZERO      # 玩家世界坐标

# ── 时间轴取景过渡（2026-11-30 camera-axis）────────────────────────────
## 两条轴要的中心不一样：
##   · 空间轴 = 房屋（屋内 `_clamp_interior`、户外 `_edge_ease` 的取景）；
##   · 时间轴 = **玩家**（`target_pos - VIEWPORT * 0.5`，**不夹取**，允许越出 lot）。
##
## 进 / 出共用同一条时长 `AXIS_SEC`（0.6s，两轴切换只有「一进一出」，进出快慢
## 本来就该对称 —— 改前 0.25s 进 / 0.45s 出，进屋像被拽、出屋像被拖，中间还夹着
## 一个说不清的停顿）。缓动换成 **ease-out cubic**：`1 - (1-k)^3`，起步就吃掉
## 60% 行程、尾巴慢慢收 —— 玩家看到的是「框一下就位、最后一点轻轻落定」，
## smoothstep 的前 10 帧几乎不动，观感上是「先发呆再滑」。
## 时间按 **delta 累加**（`_axis_t += delta`），不数帧：掉帧 / 高刷屏都走同一段
## 世界时间，60fps 只是「0.6s ≈ 36 帧」的备注，不是实现前提。
##
## 切入时间轴（仅屋内）：0.6s 从当下 offset 移到玩家正中，之后**定死**；
## 时间轴内切帧 / 推帧 offset 逐位不变 —— 「位置不动、时间在动」的直接兑现。
## 切回空间轴（仅屋内）：0.6s 平移回 `_clamp(player_centered)`，再交回跟随；
## 过渡中玩家一动（>1px）立刻取消（人已经在走了，镜头该跟人走）。
## **户外**两条路径都不进过渡：进 = 冻结当下 offset，出 = 常规跟随，与改前逐位相同。
##
## ⚠️ 这两个常量是**体验参数**：只调 AXIS_SEC / AXIS_EASE_POW，别处不用动。
##    AXIS_SEC 再短（≤0.3s）就是「一帧跳过去」，再长（≥1s）切轴就从爽点变等待。
##    AXIS_EASE_POW 3.0 = ease-out cubic；调大到 4~5 会更「先冲后磕」。
const AXIS_SEC := 0.6
const AXIS_EASE_POW := 3.0

## < 0 = 没有取景过渡；[0, _axis_dur) = 过渡中，到点收尾归 -1。
var _axis_t := -1.0
var _axis_from := Vector2.ZERO      # 过渡起点（= 当前 offset，逐位保留）
var _axis_to := Vector2.ZERO        # 过渡终点
var _axis_dur := AXIS_SEC           # 本次过渡时长
var _axis_out := false              # true = 回空间轴的过渡（只有它会被「玩家动了」取消）
var _axis_anchor := Vector2.ZERO    # 触发时的玩家坐标，用来判定「玩家动了」

# ── 取景限速（2026-12-01 cam-jitter）──────────────────────────────────
## 认下 / 交出 lot 的那一帧，旧写法是 `_clamp_offset()` 一帧把 offset 搬到位：
##   · 学校南门 gate：offset 单帧跳 621px（实测 lab/_jitter_probe.gd）；
##   · 超市南门 gate：单帧跳 372px，出「施工通道」再跳 154px。
## 这就是用户报的「进门抽搐」。改成**限速逼近落点**：每帧朝 `_clamp(跟随目标)`
## 最多走 FRAME_STEP 像素，差值 ≤8px 时逐位落定。逐帧逐轴位移恒 ≤8px ⇒ 不会再有
## 「一帧整屏搬家」。落点每帧重算（`interior_zoom` 同步缓动、玩家在走），限速 8 >
## 玩家 5px/帧 ⇒ 追得上。
## 需求 > FRAME_TELEPORT 的算**传送**（测试里 `_go()` 一帧横跨 1016px、切场景），
## 直接落位：这种位移本来就是跳的，缓过去只会把逐位断言拖红。
const FRAME_STEP := 8.0          # 取景修正每帧最大位移（px）
const FRAME_TELEPORT := 32.0     # 一帧内玩家跳这么多 = 传送（测试 `_go()` / 切场景），不缓
const FRAME_SNAP := 2000.0       # 需求大得离谱时的兜底：直接落位，别拖着走
var _hold := false               # 取景修正进行中（限速追落点，别被 `_clamp_offset()` 抢走）
var _prev_target := Vector2.ZERO # 上一帧玩家坐标（判传送）
var _teleport := false           # 本帧玩家瞬移了（`_go()` / 切场景）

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
		_sync_interior_limit()      # 认下当帧这一栋（切轴那一刻 WorldView 已刷新过）
		if _is_interior():
			# 屋内：以玩家为视角中心，0.6s ease-out 过去（不夹取，允许越出 lot）。
			frozen_offset = target_pos - _view_half()
			_start_axis_tween(frozen_offset, AXIS_SEC, false)
		else:
			# 户外：与改前逐位相同 —— 锁在切轴那一刻的视野。
			frozen_offset = offset
	elif not is_time and time_mode:
		_sync_interior_limit()
		if _is_interior():
			# 屋内：切回空间轴时以房屋为中心，0.6s 平移回去，之后交回跟随。
			_start_axis_tween(_clamp(target_pos - _view_half()), AXIS_SEC, true)
	time_mode = is_time


## 起一段取景过渡。过渡期间 offset 只由这条缓动决定（不跟随、不夹取）。
## dur 缺省 = AXIS_SEC：进 / 出共用一条时长，调用点不必再传。
func _start_axis_tween(to: Vector2, dur: float = AXIS_SEC, is_out: bool = false) -> void:
	_hold = false                            # 切轴过渡优先，清掉未走完的取景修正
	_axis_from = offset
	_axis_to = to
	_axis_dur = dur
	_axis_out = is_out
	_axis_anchor = target_pos
	_axis_t = 0.0


func _process(delta: float) -> void:
	# 传送检测（见 FRAME_TELEPORT）：这一帧玩家瞬移了 ⇒ 取景修正不做限速，直接落位。
	_teleport = target_pos.distance_to(_prev_target) > FRAME_TELEPORT
	_prev_target = target_pos

	# ⓪ 缩放过渡（室内按 lot 自动缩放）：先推一步，下面每条分支都用同一个倍率。
	_step_zoom(delta)

	# ① 回空间轴的过渡中玩家一动（>1px）⇒ 立刻取消，本帧就交回常规跟随。
	#    切入时间轴那一段不用这条：时间轴里玩家根本不能走（main.gd 只吃 W/S 推帧）。
	if _axis_t >= 0.0 and _axis_out and target_pos.distance_to(_axis_anchor) > 1.0:
		_axis_t = -1.0

	# ② 取景过渡：offset = from → to 的 ease-out cubic，**不调 _clamp_offset()**。
	#    时间按 delta 累加（不数帧）：0.6s 是真实时间，掉帧 / 高刷都走同一段。
	if _axis_t >= 0.0:
		_axis_t += delta
		var k := clampf(_axis_t / _axis_dur, 0.0, 1.0)
		var e := 1.0 - pow(1.0 - k, AXIS_EASE_POW)   # ease-out cubic：先快后慢
		offset = _axis_from.lerp(_axis_to, e)
		if k >= 1.0:
			offset = _axis_to                  # 收尾逐位落在终点
			_axis_t = -1.0
		_sync_backdrop()
		_sync_interior_limit()            # 过渡期只认 lot，不夹取
		_apply()
		return

	# ③ 时间轴：屋内 offset 钉在玩家正中（不夹取、不跟随、切帧逐位不变）；
	#    户外保持改前的「冻结值 + 常规跟随公式」，两轴行为差只在这一处分支。
	if time_mode:
		if _is_interior():
			offset = frozen_offset
			_sync_backdrop()
			_sync_interior_limit()
		else:
			var t := clampf(delta * FOLLOW, 0.0, 1.0)
			offset = offset.lerp(frozen_offset, t)
			_clamp_offset()
			_sync_backdrop()
			_sync_interior_limit()
		_apply()
		return

	# ── 常规空间轴：户外逐字等价；门内 / 有修正时改走限速逼近落点（见 FRAME_STEP）。
	#    先认下这一帧的 lot（只认不夹）：交接那一帧的夹取必须在下面的限速里做，
	#    否则「lerp 5px + 限速 8px」会在同一帧叠成 13px。
	_sync_interior_limit()
	var target: Vector2 = _edge_ease(target_pos - VIEWPORT * 0.5)
	var t2 := clampf(delta * FOLLOW, 0.0, 1.0)
	# 取景修正进行中（刚认下/交出 lot，或缩放正在缓动）：落点每帧都在动，
	# 这一帧只许限速逼近，**不许**再叠一层 lerp 跟随。
	if _hold or (_is_interior() and _zoom_t >= 0.0):
		_track_clamped(target, _teleport)
	elif _teleport:
		# 传送（切场景 / `_go()` 一帧横跨整幅图）：本来就该一帧落位。走 lerp 会把它
		# 拖成一帧 180px 的追赶（camera_jitter_check J5 的逐位断言就是这么红的）。
		offset = _clamp(target)
	else:
		offset = offset.lerp(target, t2)
		_clamp_offset()             # 其余情况与加入室内视图之前**逐字相同**
	_sync_backdrop()
	_apply()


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


## 室内夹取：可见世界矩形 = VIEWPORT / interior_zoom（缩放 < 1 时一屏看到的世界更大）。
## 某一轴 lot 塞不下视口 ⇒ 该轴正常 clamp 到 [lo, lo + size - view]（在屋里滑动）；
## 塞得下 ⇒ 该轴居中（`lo + size/2 - view/2`，允许为负：黑边）。
func _clamp_interior(v: Vector2) -> Vector2:
	var view: Vector2 = VIEWPORT / interior_zoom
	var lo := interior_limit.position
	var sz := interior_limit.size
	var cx: float = lo.x + sz.x * 0.5 - view.x * 0.5
	if sz.x > view.x:
		cx = clampf(v.x, lo.x, lo.x + sz.x - view.x)
	var cy: float = lo.y + sz.y * 0.5 - view.y * 0.5
	if sz.y > view.y:
		cy = clampf(v.y, lo.y, lo.y + sz.y - view.y)
	return Vector2(cx, cy)


## 限速逼近落点（见 FRAME_STEP 注释）：每帧最多 FRAME_STEP px，差值够小就逐位落定。
## 落点 = `_clamp(target)`，每帧重算。`teleport` = 玩家这一帧瞬移了（`_go()` / 切场景）：
## 那种位移本来就是跳的，缓过去只会把逐位断言拖红，直接落位。
func _track_clamped(target: Vector2, teleport: bool = false) -> void:
	var want: Vector2 = _clamp(target)
	var d := want - offset
	if teleport or d.length() <= FRAME_STEP or d.length() > FRAME_SNAP:
		offset = want
		_hold = false
		return
	offset += d.normalized() * FRAME_STEP
	_hold = true


func _apply() -> void:
	# 缩放档（interior_zoom ≠ 1，且确实在屋里）下屏幕坐标 = (世界 + position) * interior_zoom
	#   ⇒ position = -offset * interior_zoom（**不是** -offset —— 缩放会把位移一起放大，
	#   少乘一个 zoom 时屏幕会落到世界另一端，实测表现为「整屏一片地面色 + 屋子在画外」）。
	#   为了像素对齐，先把 offset*zoom 落到整数（它的逆正好让 offset 落在 1/zoom 网格上）。
	#   1.0 时走下面这条老路径（逐字未变）。
	if interior_zoom != INTERIOR_ZOOM and interior_limit.size.x > 0.0:
		position = Vector2(
			-floorf(offset.x * interior_zoom),
			-floorf(offset.y * interior_zoom))
		return
	position = -offset.floor()


## 视口半宽按**当前缩放**折算成世界坐标：缩放 < 1 时一屏看到的世界更大，
## 「玩家正中」要按同样倍数往回收，玩家才会真落在屏幕中心。
## interior_zoom = 1 时与 `VIEWPORT * 0.5` **逐位相同**（除以 1.0 是精确的）。
func _view_half() -> Vector2:
	return VIEWPORT * 0.5 / interior_zoom


## 室内视图的开关：只从兄弟节点 WorldView **只读**取「在不在屋里 / 这一栋的 lot」，
## 与 _sync_backdrop() 同一套写法（不改 WorldView 一个字；world_view 才是判定的唯一主人）。
## 值真变了才重算一次 —— 户外时 interior_limit 保持空 Rect2，一切走原路径。
##
## 交接那一帧**不再**瞬时 `_clamp_offset()`（那是单帧 372~621px 的整屏搬家）：
## 只置 `_hold`，由下一帧的限速跟随把 offset 连续送到新落点。
## 时间轴 / 切轴过渡里 offset 由那两条路径自己决定，`_hold` 也会在它们结束后再生效。
func _sync_interior_limit() -> void:
	var r := _read_interior_limit()
	if r == interior_limit:
		return
	_adopt_interior_limit(r)
	_hold = true                        # 从这一帧起走限速逼近（≤ FRAME_STEP/帧）


## 当前是不是在屋里（= 有 lot）。与 _clamp() 用同一个判据，别处也统一走这里。
func _is_interior() -> bool:
	return interior_limit.size.x > 0.0 and interior_limit.size.y > 0.0


## 只读取「当前这一栋的 lot」：不在室内 / 没有 WorldView ⇒ 空 Rect2（户外）。
func _read_interior_limit() -> Rect2:
	var wv := get_node_or_null("WorldView")
	if wv == null or not bool(wv.call("is_interior")):
		return Rect2()
	var lr: Variant = wv.call("interior_lot_rect")
	if lr is Rect2:
		return lr
	return Rect2()


## 认下新的 lot（状态部分）。**不夹取**——调用方决定要不要 `_clamp_offset()`。
## 顺带按这批地皮定缩放档：
##   · 出屋 ⇒ **立刻**回 1.0（户外必须与改前逐位相同；出屋那一跳由黑幕/0.15s 淡出兜住，
##     而 0.6s 慢慢缩回会让户外那几帧「位置按 1x 算、画面按 <1x 缩放」错位）；
##   · 进屋 / 帧内换一栋 ⇒ 开一段 0.6s 缓动（和切轴同一条曲线），别在一帧里把整屏缩掉。
func _adopt_interior_limit(r: Rect2) -> void:
	interior_limit = r
	var z := _zoom_for(r)
	if r.size.x <= 0.0 or r.size.y <= 0.0:
		interior_zoom = INTERIOR_ZOOM
		_zoom_target = INTERIOR_ZOOM
		_zoom_t = -1.0
	elif z != _zoom_target or _zoom_t >= 0.0:
		_zoom_from = interior_zoom
		_zoom_target = z
		_zoom_t = 0.0
	_sync_scale()


## 这一栋该缩到多少（1.0 = 不缩）。规则见 INTERIOR_ZOOM_MIN 上方的注释。
func _zoom_for(r: Rect2) -> float:
	if r.size.x <= 0.0 or r.size.y <= 0.0:
		return INTERIOR_ZOOM
	# 两条边同真 ⇒ 都放不下：保持 1.0（既有「屋里走动」体验，market 的逐轴夹取靠这条）。
	# 都放得下时**不再**硬回 1.0：仍按 INTERIOR_ZOOM_MARGIN 算一遍，让整块室内 + 四边
	# 64px 余量正好铺满屏（学校室内 1152×544 ⇒ 0.9），否则取景框会把屋子顶到屏幕边缘
	# （左右余量 0px）。放得宽松的房子算出来 >1，夹到 1.0，与旧口径逐位相同。
	if r.size.x > VIEWPORT.x and r.size.y > VIEWPORT.y:
		return INTERIOR_ZOOM
	var z: float = minf(
		VIEWPORT.x / (r.size.x + INTERIOR_ZOOM_MARGIN * 2.0),
		VIEWPORT.y / (r.size.y + INTERIOR_ZOOM_MARGIN * 2.0))
	return clampf(minf(z, 1.0), INTERIOR_ZOOM_MIN, 1.0)


## 缩放过渡：与切轴同一条 ease-out cubic（AXIS_SEC / AXIS_EASE_POW），逐帧单调。
func _step_zoom(delta: float) -> void:
	if _zoom_t < 0.0:
		return
	_zoom_t += delta
	var k := clampf(_zoom_t / AXIS_SEC, 0.0, 1.0)
	interior_zoom = lerpf(_zoom_from, _zoom_target, 1.0 - pow(1.0 - k, AXIS_EASE_POW))
	if k >= 1.0:
		interior_zoom = _zoom_target
		_zoom_t = -1.0
	_sync_scale()


## 把倍率同步到节点 scale（WorldView 等子节点跟着缩放）。户外恒为 1。
func _sync_scale() -> void:
	scale = Vector2(interior_zoom, interior_zoom) if _is_interior() else Vector2.ONE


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