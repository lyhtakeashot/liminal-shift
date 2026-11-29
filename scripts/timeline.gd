extends RefCounted

## 时间轴管理器。只管三件事：当前帧、轴的状态、能不能过去。
##
## 三处刻意的设计选择，见 HANDOFF §2.5 / §3.4：
## 1. W/S 在两个轴里复用同一个 action，语义靠 axis 分派 —— 不另建 time_forward。
## 2. 推时间不做「弹回去」，也不做「顶住了」：目标帧把这个位置压进实体时，
##    时代照常前进，主角进入「卡墙虚化」(phasing)，由玩家自己走出来
##    （house-spec §8.3）。虚化是兜底，不是正常玩法 —— 空气墙对齐是地图线的活。
## 3. 虚化位移不查 is_free()，但**绝不允许出世界矩形**（用户 2026-11-26 口径）。
## 4. R1c（2026-11-27 用户口径）：「虚化中＝正常速度连续四向移动」，不是 A/D 离散步子、
##    更不是弹射。位移走 move_phased()（只 clamp 边界 + 出墙即 exit_phasing），
##    旧的 move_phasing()/push_in()/push_out() 只留给老单测，主循环不再调用。
## 5. 家具也是实体（2026-11-29）：`solid_free()` = 不撞墙 + 不撞家具，三处 is_free 判定
##    （推帧落点 / 虚化退出 / 找最近自由点）全部换成它。**门口、院子、道路、田不受影响** ——
##    家具自己一行都不压门洞格（数据侧已验证），粗筛又只认「玩家中心在 lot 内」。

const FrameData = preload("res://scripts/frame_data.gd")
## 家具实体（2026-11-29 用户实测口径：「主角能直接从家具里穿行」）。
## 家具是房子数据里的 rect 列表，world_view 只负责画、FrameData 只收墙 ——
## 所以「家具挡人」这一层必须自己在这里补（见 furniture_free()）。
const HouseShape = preload("res://scripts/house_shape.gd")

enum Axis { SPACE, TIME }

signal axis_changed(axis: int)
signal frame_changed(index: int, frame: FrameData)
signal out_of_range(index: int)    # 已经到时间轴这一头，再推也没有更远的年代
signal phasing_changed(on: bool)   # 进入 / 退出卡墙虚化

const FRAMES_PATH := "res://data/frames.json"

## 虚化位移的三档常量（house-spec §8.3 / HANDOFF §3.4.1）：
## 单步 8px（比一格 32px 小，保证不会一步跨过一堵墙）、
## 往外最多退 256px（约 8 格，够从任何房子 / 山体里退出来）、
## 往里最多推 48px（1.5 格，够避免「一直卡在同一条墙线里」）。
const PHASE_STEP := 8.0
const PHASE_OUT_MAX := 256.0
const PHASE_IN_MAX := 48.0
const PHASE_FALLBACK_R := 96.0

var axis: int = Axis.SPACE
var index: int = 0
var frames: Array = []            # Array[FrameData]
var char_pos: Vector2 = Vector2.ZERO
var world_size := Vector2(1280, 720)   # 可玩范围，从 frames.json 的 world 读
var phasing := false             # 卡墙虚化中（当前帧把 char_pos 压进实体）
var phase_origin: Vector2 = Vector2.ZERO   # 进入虚化时的坐标，对外可做落点提示

## 家具碰撞层缓存：帧下标 → Array[Dictionary{id, lot: Rect2, rects: Array[Rect2]}]。
## 为什么要有这层缓存：move_space() 每帧要连查 3~4 次（分轴 try_x/try_y + 虚化退出），
## 而一帧里有 4 栋房子、最多 154 件家具；每次都重算 world 坐标的 Rect2 纯属白烧 CPU。
## 同一帧同一栋只在首次查询时展开一次，之后只剩 Rect2 求交。
## 生命周期：只在 load_frames() 里清空 —— 帧表重载是唯一会让它失效的事件。
var _furn_layers: Dictionary = {}

## 门洞走廊缓存：帧下标 → Array[Rect2]（门格矩形向外各放 DOOR_SLACK）。
## 与 _furn_layers 同一生命周期（只在 load_frames() 里清空）。
var _door_zones: Dictionary = {}

## 门洞「贴身家具」豁免缓存：帧下标 → Array[Rect2]（门格矩形向外各放 DOOR_SLACK + 一格）。
## 只用于 solid_free() 里放行家具，**不改 furniture_free() 自己的语义**——
## _mdtest/furniture_solid_check.gd 的 [1] 就是拿 frames[].is_free 和 furniture_free
## 逐点对比来证明「家具差异全部可解释」，一旦把豁免塞进 furniture_free 它就整片变红。
var _door_near: Dictionary = {}

## 拆墙豁口缓存：帧下标 → Array[Rect2]（demolished 墙格放 DOOR_SLACK）。
var _rubble_zones: Dictionary = {}

## —— A1 · 推帧音效的两个回调（由 main.gd 在 _ready 里注入）——
## 为什么不在这里直接写 `Aud.play("shift_fwd")`：`-s` 单测（greybox_check / phasing_check）
## 在 autoload 注册**之前**就 preload 本文件并调 step_time()，写 autoload 全局名会
## `SCRIPT ERROR: Compile Error: Identifier not found: Aud`，整个单测编译失败。
## 所以分工是：本文件决定「推的是往前还是往后」，谁发声由 main.gd 决定。
var sfx_fwd: Callable = Callable()
var sfx_back: Callable = Callable()


func load_frames() -> bool:
	var f := FileAccess.open(FRAMES_PATH, FileAccess.READ)
	if f == null:
		push_error("读不到帧表：%s" % FRAMES_PATH)
		return false

	var raw := f.get_as_text()
	f.close()

	var parsed: Variant = JSON.parse_string(raw)
	if parsed == null or typeof(parsed) != TYPE_DICTIONARY:
		push_error("帧表不是合法 JSON：%s" % FRAMES_PATH)
		return false

	var d: Dictionary = parsed

	# 世界边界（frames.json 的 world.width/height）；缺就退回内部分辨率
	var wd: Dictionary = d.get("world", {})
	world_size = Vector2(float(wd.get("width", 1280)), float(wd.get("height", 720)))

	frames.clear()
	_furn_layers.clear()   # 帧表重建 ⇒ 旧帧的家具层全部作废
	_door_zones.clear()    # 同上：门洞走廊也是按帧展开的
	_door_near.clear()     # 同上：门洞贴身家具豁免
	_rubble_zones.clear()  # 同上：拆墙豁口同理
	for item in d.get("frames", []):
		var fd = FrameData.new()
		fd.setup(item)
		frames.append(fd)

	if frames.is_empty():
		push_error("帧表里一帧都没有")
		return false

	# 起始帧：读 frames.json 的 start_frame（house-spec 2026-11-19 拍板：从 A5 2026 开局）。
	# 缺省 / 写错 ⇒ 退回最后一帧（那正是 A5）—— 不许因为一个字符串让游戏起不来。
	var start_id := String(d.get("start_frame", ""))
	index = frames.size() - 1
	if start_id != "":
		var found := false
		for i in frames.size():
			if frames[i].id == start_id:
				index = i
				found = true
				break
		if not found:
			push_warning("start_frame「%s」不在帧表里，退回最后一帧 %s" % [start_id, frames[index].id])

	# 起点坐标：五帧共用同一个位置（玩法的「位置不变」全靠这个）
	var sp: Array = d.get("start_pos", [150, 250])
	char_pos = Vector2(float(sp[0]), float(sp[1]))
	axis = Axis.SPACE
	phasing = false
	phase_origin = char_pos
	return true


func current() -> FrameData:
	return frames[index]


func frame_max() -> int:
	return frames.size() - 1


func toggle_axis() -> void:
	axis = Axis.TIME if axis == Axis.SPACE else Axis.SPACE
	axis_changed.emit(axis)


## 沿时间轴推一步。dir = +1 向未来，-1 向过去。
## 越界返回 false（只在两头发生时），时代不变。
## 推进成功**一律返回 true**：落在实体里不拦截，改为进入 phasing（house-spec §8.3）。
func step_time(dir: int) -> bool:
	var target := index + dir
	if target < 0 or target > frame_max():
		out_of_range.emit(index)
		return false

	index = target
	# A1 · 推帧音效：+1 / −1 两个分支（同一个函数内），越界的那条 return 不响。
	# 本文件里 step_time() 是推帧的唯一入口（键盘 / 滚轮 / UI 之外没有第二条路），
	# 所以声音只挂这一处就不会漏。
	if dir > 0:
		if sfx_fwd.is_valid():
			sfx_fwd.call()
	elif dir < 0:
		if sfx_back.is_valid():
			sfx_back.call()
	frame_changed.emit(index, current())

	# 注意这里用 char_pos（空间轴冻结下来的位置），不是时间轴里的任何新坐标。
	# 家具也算实体：目标帧在那儿摆了张桌子，人就是被压在桌子里 → 同样进虚化。
	if solid_free(char_pos):
		exit_phasing()
	else:
		enter_phasing()
	return true


## 进入卡墙虚化。虚化期间 is_walkable() 只守世界边界，主循环的位移走 move_phased()。
func enter_phasing() -> void:
	if phasing:
		return
	phasing = true
	phase_origin = char_pos
	phasing_changed.emit(true)


## 退出卡墙虚化（落到自由面了）。
func exit_phasing() -> void:
	if not phasing:
		return
	phasing = false
	phasing_changed.emit(false)


## 角色中心能不能落在世界矩形里（含半径）。虚化只守这一条。
func in_world(at: Vector2) -> bool:
	var r := FrameData.CHAR_RADIUS
	return at.x >= r and at.y >= r and at.x <= world_size.x - r and at.y <= world_size.y - r


## 某个点能不能站：不越界 + 不撞墙 + 不撞家具。
## 地图边缘是「隐形墙」—— 比画一圈实体墙省事，且不会挡视线。
## ⚠️ 虚化期间只守边界：人本来就站在实体里，再拿 solid_free() 判会把他钉死在原地。
func is_walkable(at: Vector2) -> bool:
	if not in_world(at):
		return false
	if phasing:
		return true
	return solid_free(at)


## 墙 + 家具一起判：站得住 = 不撞墙也不撞家具。
## 为什么不把家具塞进 FrameData.is_free()：FrameData 是「一帧的几何快照」，纯数据、
## 可复用、不认时间轴；家具层要跟着「当前第几帧 + 缓存」走，塞过去会让 FrameData
## 反过来依赖时间轴。留在这里，FrameData 的语义（墙）一点没动。
##
## 2026-11-29 门洞豁免（用户实测「明明门在那儿，就是进不去」）：
## 门洞只有 **1 格 = 32px**，而人身是 28px ⇒ 中线左右各只剩 **2px** 容错。
## 玩家必须精确踩在门格中线上才过得去，稍微偏一点就被两侧墙体卡住
## （`is_free()` 是 28×28 方框求交，偏 3px 就已经压进邻格墙）。
## 这不是「门被堵住」，而是「门太窄、判定太硬」——全图 103 个门格都有这个问题，
## 只是玩家先去试了陆家和磨坊。
## 解法：门格矩形向外各放 DOOR_SLACK=8px 做成**走廊白名单**，落在走廊里的点
## 跳过**墙**判定；家具判定照旧（桌子摆门口照样挡人）。
## 效果：32px 门洞的实际可站带宽 32 → 48px，人身 28px ⇒ 容错 ±10px。
## 只放宽「门口这一小段」，地图其它几何一格未动，五帧实心集合不受影响。
const DOOR_SLACK := 8.0

## 门洞「贴身家具」豁免半径：门格矩形再向外放一格（32px）。
## 为什么需要：沈家 a1 (10,2)、a4 (10,16)/(10,20)/(10,24) 这几道门，
## 家具（柜/床）紧贴着门内侧摆，家具矩形内收 4px 后仍把门洞整条横截堵死——
## 探针窗口里门洞西侧 v=-24..+24 整片是家具，人从门里出不去。
## 处理方式按用户口径：**给门洞附近 1 格开豁免**，而不是关掉整层家具判定。
const DOOR_FURN_REACH := 32.0


func solid_free(at: Vector2) -> bool:
	if not current().is_free(at) and not in_door_corridor(at) and not in_rubble(at):
		return false
	if not furniture_free(at):
		return in_door_near(at)
	return true


## 是否落在「门洞贴身家具豁免」里（门格矩形放 DOOR_SLACK + 一格）。
func in_door_near(at: Vector2) -> bool:
	for zone in _door_near_of(index):
		if (zone as Rect2).has_point(at):
			return true
	return false


## 是否落在「门洞走廊」里（门格矩形放 DOOR_SLACK 后的白名单）。
func in_door_corridor(at: Vector2) -> bool:
	for zone in _door_zones_of(index):
		if (zone as Rect2).has_point(at):
			return true
	return false


## 是否落在「拆墙豁口」里（houses_data.json 的 `demolished` 墙格）。
##
## 为什么这一层必须存在（2026-11-29 用户实测两条）：
##   · a3 陆家「墙都已经消失了不少，但还是没法进去，这里的墙的实体没处理好」
##     —— A3 陆家南墙 (1,10)(2,10)(7,10)(8,10)(9,10) 等 20 格进了 `demolished`，
##     美术画成**半高的残砖**；而 house_shape.gd 的口径是「拆墙只改渲染高度、碰撞恒为整格」，
##     于是玩家看着一片塌掉的墙走过去，却被看不见的整格 AABB 挡住。
##   · a3 磨坊「门应该被挡住了」—— A2 磨坊在 (8,5) 有一道门，A3 改成
##     `demolished` 的 (8,5)..(13,5) 一整排（粮站改建、墙塌了），但碰撞仍按整格挡，
##     结果「粮站账房 / 收购厅」两间从院门一步都进不去（探针：室内可达 0/16、0/24）。
## 所以这一层只做一件事：**把「画成残垣的墙格」在碰撞上真的打开**，
## 让「看得见的豁口」＝「走得过去的豁口」。家具判定照旧。
## 覆盖范围刻意与渲染口径一致（同一个 `demolished` 表），不另设一套几何。
func in_rubble(at: Vector2) -> bool:
	for zone in _rubble_zones_of(index):
		if (zone as Rect2).has_point(at):
			return true
	return false


## 取第 fi 帧的门洞走廊（首次查询时展开，之后命中缓存）。
## 门洞几何只有一处真相来源：HouseShape.door_rects()（'D' 房门 + 'G' 院门）。
func _door_zones_of(fi: int) -> Array:
	if _door_zones.has(fi):
		return _door_zones[fi]

	var zones: Array = []
	var near: Array = []
	if fi >= 0 and fi < frames.size():
		for s in frames[fi].shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) != "house":
				continue
			var data := HouseShape.house(String(sd.get("id", "")))
			if data.is_empty():
				continue
			var sp: Array = sd.get("pos", [0, 0])
			var hpos := Vector2(float(sp[0]), float(sp[1]))
			for item in HouseShape.door_rects(data, hpos):
				var dd: Dictionary = item
				var base: Rect2 = dd["rect"]
				zones.append(base.grow(DOOR_SLACK))
				near.append(base.grow(DOOR_SLACK + DOOR_FURN_REACH))
	_door_zones[fi] = zones
	_door_near[fi] = near
	return zones


## 取第 fi 帧的「门洞贴身家具豁免」矩形（与 _door_zones_of 同一次展开，共用缓存）。
func _door_near_of(fi: int) -> Array:
	if not _door_near.has(fi):
		_door_zones_of(fi)
	return _door_near.get(fi, [])


## 取第 fi 帧的「拆墙豁口」矩形（demolished 表里**确实是墙格**的那些）。
## 只收 grid 里是 '#' 的格：demolished 里偶尔会写上室内 / 院子的格子（历史遗留），
## 那些地方本来就能走，收进来只会白白扩大白名单。
func _rubble_zones_of(fi: int) -> Array:
	if _rubble_zones.has(fi):
		return _rubble_zones[fi]

	var zones: Array = []
	if fi >= 0 and fi < frames.size():
		for s in frames[fi].shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) != "house":
				continue
			if not bool(sd.get("solid", false)):
				continue   # 不挡人的房子，墙格本来就不进 solid_rects
			var data := HouseShape.house(String(sd.get("id", "")))
			if data.is_empty():
				continue
			var demo: Array = data.get("demolished", [])
			if demo.is_empty():
				continue
			var sp: Array = sd.get("pos", [0, 0])
			var hpos := Vector2(float(sp[0]), float(sp[1]))
			var lot: Array = data.get("lot", [0, 0, 0, 0])
			var grid := HouseShape.grid_of(data)
			for item in demo:
				var cell: Array = item
				var gx := int(cell[0]) - int(lot[0])
				var gy := int(cell[1]) - int(lot[1])
				if gy < 0 or gy >= grid.size():
					continue
				var row := String(grid[gy])
				if gx < 0 or gx >= row.length() or row[gx] != "#":
					continue
				zones.append(Rect2(
					hpos.x + float(cell[0]) * HouseShape.TILE,
					hpos.y + float(cell[1]) * HouseShape.TILE,
					HouseShape.TILE, HouseShape.TILE).grow(DOOR_SLACK))
	_rubble_zones[fi] = zones
	return zones


## 家具实体判定：脚下 28×28 的方框（CHAR_RADIUS=14，与撞墙同一套 probe）碰到
## 任何一件家具就算撞 —— 只判中心点会让贴边穿模（人半个身子插进桌子里）。
##
## 两级判定（用户任务书 §2 的性能要求：不要每帧遍历 22 栋 × 661 件）：
##   1) 粗筛：玩家中心是否落在**这一栋房子的 lot 矩形**里 —— 不在就整栋跳过。
##      一定要用**中心点**而不是 probe 方框：站在院子 / 门口贴着外墙时方框会压进 lot，
##      用方框粗筛会把「靠墙那件家具」的碰撞扩散到墙外，门就堵了。
##   2) 精筛：只在这栋的家具矩形里逐一求交。
## 家具层按帧下标缓存（_furn_layers），同一帧同一栋只展开一次。
## 家具碰撞矩形向内收缩量（像素）。见 furniture_free() 里的注释。
const FURN_INSET := 4.0


func furniture_free(at: Vector2) -> bool:
	var layers := _furniture_layers(index)
	if layers.is_empty():
		return true
	var r := FrameData.CHAR_RADIUS
	var probe := Rect2(at.x - r, at.y - r, r * 2.0, r * 2.0)
	for layer in layers:
		var ld: Dictionary = layer
		var lot: Rect2 = ld["lot"]
		if not lot.has_point(at):
			continue
		for rect in ld["rects"]:
			# 家具矩形向内收 4px：否则 32px 行距 - 28px 人身 => 走道只剩 4px，教室几乎无法通行。
			# 收缩后走道 12px，仍不可能穿过家具中心。
			if (rect as Rect2).grow(-FURN_INSET).intersects(probe):
				return false
	return true


## 取第 fi 帧的家具碰撞层（首次查询时构建，之后命中缓存）。
##
## 只认 type=="house"：家具挂在房子数据上，山体 / 河 / 路没有家具。
## 这里不筛 solid 标记 —— solid 管的是「这栋墙挡不挡人」，家具是摆在那儿的实物；
## 当前帧表里 4 栋房子都是 solid，这条只是兜底口径（装饰房里的桌子照样是桌子）。
## 「只挡这一帧该位置确实存在的房子」由 fi 本身保证：A1 的磨坊家具不会挡 A5 的人。
func _furniture_layers(fi: int) -> Array:
	if _furn_layers.has(fi):
		return _furn_layers[fi]

	var layers: Array = []
	if fi >= 0 and fi < frames.size():
		for s in frames[fi].shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) != "house":
				continue
			var hid := String(sd.get("id", ""))
			var data := HouseShape.house(hid)
			if data.is_empty():
				continue
			var sp: Array = sd.get("pos", [0, 0])
			var hpos := Vector2(float(sp[0]), float(sp[1]))
			var rects: Array = []
			for item in HouseShape.furniture_rects(data, hpos):
				var fr: Dictionary = item
				rects.append(fr["rect"])
			layers.append({
				"id": hid,
				"lot": HouseShape.lot_rect(data, hpos),
				"rects": rects,
			})
	_furn_layers[fi] = layers
	return layers


## 家具碰撞缓存的唯一作废入口。
## 为什么需要：「哪些家具存在」不是常量 —— 墙基暗龛这类隐藏家具在玩家收集到
## 对应线索前不进 `furniture_rects()`，收集成功的那一瞬间它才出现（变成实心）。
## 缓存不清就会「看得见、走不过去」，直到玩家跳帧或重开。
## ⚠️ 别改成每帧清：A5 有 346 件家具，`furniture_free()` 单次全量重建实测 158ms。
func invalidate_furniture_cache() -> void:
	_furn_layers.clear()


## 空间轴移动。返回实际落点（可能因为撞墙或越界而小于期望位移）。
func move_space(delta: Vector2) -> Vector2:
	if delta == Vector2.ZERO:
		return char_pos

	# 分轴推进：撞墙时还能沿墙滑，手感比整块移动好得多。
	var next := char_pos

	var try_x := Vector2(next.x + delta.x, next.y)
	if is_walkable(try_x):
		next.x = try_x.x

	var try_y := Vector2(next.x, next.y + delta.y)
	if is_walkable(try_y):
		next.y = try_y.y

	char_pos = next
	return char_pos


# --- 卡墙虚化位移（house-spec §8.3 / R1c）-------------------------------------

## 四向方向向量（R1c）。参数是四个动作的 `Input.get_action_strength()`。
##
## 为什么这条纯逻辑放在 timeline.gd 而不是 main.gd：`-s` 单测（phase_move_check）在
## autoload 注册之前跑，而 main.gd 直接写 `Aud.play(...)`，**无法被 preload**
## （`Compile Error: Identifier not found: Aud`）。放这里，单测能验「四向 + 归一化」
## 本身，运行时的 main.gd 也调同一份实现 —— 不存在「测试算一套、界面算另一套」。
## four_way=false：时间轴模式下 W/S 归时间轴（§1.5），只留左右横移。
static func dir_from_strengths(left: float, right: float, up: float, down: float,
		four_way: bool = true) -> Vector2:
	var d := Vector2(right - left, down - up)
	if not four_way:
		d.y = 0.0
	if d.length() > 1.0:
		d = d.normalized()
	return d


## 虚化位移（R1c）：按调用方给的速度连续推进 —— **正常速度连续移动，不是离散步子**。
##
## 与 move_space() 的分工：
## · 不查 `is_walkable()`（虚化中人本来就在实体里，查了会把自己钉死）；
## · 唯一硬约束是世界矩形：落点 clamp 到 `[r, world_size - r]`，绝不漏出地图；
## · 落点一旦是自由面（`solid_free()`：墙和家具都不撞）就**当场** `exit_phasing()` ——
##   phasing_changed 照常发，从这一帧起 `is_walkable()` 恢复查实体，
##   所以「实体化之后还想穿回墙里」自然被挡（不存在免碰撞窗口）。
##
## 返回「推进后是否仍压在实体里」：false = 这一帧已经出墙（可能没入力也算），
## 调用方据此收尾（不必自己再置 phasing）。
func move_phased(delta_pos: Vector2) -> bool:
	if not phasing:
		return false
	if delta_pos != Vector2.ZERO:
		var r := FrameData.CHAR_RADIUS
		char_pos = Vector2(
			clampf(char_pos.x + delta_pos.x, r, world_size.x - r),
			clampf(char_pos.y + delta_pos.y, r, world_size.y - r))
	if solid_free(char_pos):
		exit_phasing()
		return false
	return true


## 虚化位移：8px 一步直接改 char_pos，**不查 is_walkable()**。
## 每步落地若已经是自由面（solid_free：墙 + 家具都不撞），就自动退出虚化并停住。
## 唯一硬约束：不许出世界矩形 —— 到边缘就夹住并停。
## ⚠️ R1c 起主循环不再走这里（离散步子 / 弹射感，见 move_phased）；本函数与
## push_in()/push_out() 只为老单测（phasing_check 的 P4/P5/B）保留，别再接线。
func move_phasing(delta: Vector2) -> Vector2:
	var dist := delta.length()
	if dist < 0.001:
		return char_pos

	var dir := delta / dist
	var r := FrameData.CHAR_RADIUS
	while dist > 0.001:
		var step := minf(PHASE_STEP, dist)
		var next := char_pos + dir * step
		dist -= step
		if not in_world(next):
			# 贴到世界边缘：把落点夹在矩形里，然后停（不再继续往外）
			var edge := Vector2(
				clampf(next.x, r, world_size.x - r),
				clampf(next.y, r, world_size.y - r))
			if edge.distance_to(char_pos) > 0.001:
				char_pos = edge
			break
		char_pos = next
		if solid_free(char_pos):
			exit_phasing()
			break
	return char_pos


## 「往里走」：沿 dir（玩家当前朝向）往实体深处走，最多 PHASE_IN_MAX。
## 里面如果已经是空的，那一步就会自动退出虚化。
func push_in(dir: Vector2) -> Vector2:
	if not phasing:
		return char_pos
	var d := dir.normalized() if dir.length() > 0.001 else Vector2.DOWN
	return move_phasing(d * PHASE_IN_MAX)


## 「往外走」：退到最近的自由表面。三级规则（house-spec §8.3 / §2.4）：
## 1) 沿 -dir 直线回退（8px 一步），第一个自由点即落点，最多 256px；
## 2) 还不行 ⇒ 在当前坐标周围找最近自由点（16 方向 × 半径 8..96px）；
## 3) 还不行 ⇒ 原地不动、仍是虚化（绝不把人丢进虚空；再按一次会重新试）。
## ⚠️ 第 1、2 步都会**一次性位移几百像素**，正是用户 2026-11-27 说的「弹射」。
## R1c 起主循环不再调它（改走 move_phased 连续移动），保留只为 phasing_check 的老断言。
func push_out(dir: Vector2) -> Vector2:
	if not phasing:
		return char_pos

	var d := dir.normalized() if dir.length() > 0.001 else Vector2.DOWN
	move_phasing(-d * PHASE_OUT_MAX)
	if not phasing:
		return char_pos

	var spot: Variant = _nearest_free(char_pos)
	if spot == null:
		return char_pos
	char_pos = spot
	exit_phasing()
	return char_pos


## 以 at 为心，按半径递增找最近的可站格心；找不到返回 null。
## 只在「往外」的直线回退失败时才用，兜底「人站在凸字形山体里、背后是更厚的墙」。
func _nearest_free(at: Vector2) -> Variant:
	var base := current()
	var radius := PHASE_STEP
	while radius <= PHASE_FALLBACK_R + 0.001:
		for k in 16:
			var ang := TAU * float(k) / 16.0
			var c := at + Vector2(cos(ang), sin(ang)) * radius
			if not in_world(c):
				continue
			if base.is_free(c) and furniture_free(c):
				return c
		radius += PHASE_STEP
	return null