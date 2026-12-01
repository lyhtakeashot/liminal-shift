extends RefCounted

## 房子的数据中间层（BUILD-A1 §4.2）：
## 读 _ref/houses/houses_data.json，把一栋房子展开成：
##   - grid_of()      抄 gen_all_houses.py 的 build_grid()，出 '#'/'.'/'D'/'G'/' ' 字符网格
##   - solid_rects()  墙体（'#' 格）→ 世界坐标 Rect2 列表；门洞（D/G）留空、lot 边界不做阻挡
##   - hotspots()     furniture 里 clue=true 的家具 → 检视点（落在家具矩形中心，reach 默认 34）
## 不引 physics。碰撞继续走 frame_data.gd 的纯 AABB。
##
## houses_data.json 在 _ref/ 下（项目根目录内，属 res://），用 FileAccess 直接读
## （BUILD-A1 §4.2 办法 A：一份真相源；将来配 Web 导出时把它加进 include_filter）。

const TILE := 32.0

## 墙高（渲染专用，DECIDE D3 / house-spec §4.5.2）。
## 观察者在东南方向：
##   墙的**室内侧**朝南/朝东 → 这是北墙/西墙 → 画全高（= 一格）
##   墙的**室内侧**朝北/朝西 → 这是南墙/东墙 → 画半高（= 半格）
## ⚠️ WALL_HALF 是南墙/东墙的**正常**渲染高度，不是拆墙标记（拆墙格已整格消失，见下）。
## 拆墙表（demolished）里的格 = 已经拆掉的墙：**不画、也不挡**（2026-11-29 用户口径：
## 「画面上画出来的才有碰撞体积，画面上没有的一律不做碰撞」）。
const WALL_FULL := 32.0
const WALL_HALF := 16.0

const DATA_PATH := "res://_ref/houses/houses_data.json"

## 证物档案（2026-11-29「得知之前不可见」线）。
## 家具字典带 `hidden_until` 键时，该证物没收集到之前这件家具**整个不存在**：
## 不画（world_view 只吃 furniture_rects）、不可检视（hotspots）、不挡路
## （timeline 的家具层也只吃 furniture_rects）。
## ⚠️ 判据一律走字段，不写死家具名 —— 以后别的隐藏物直接加同样一行即可。
const EvidenceStore = preload("res://scripts/evidence_store.gd")

# ---- 配色（与 _ref/houses/gen_all_houses.py 的 C 表一致，占位块用）----
const WALL_COLOR := Color("#8c6b4a")
const WALL_TOP := Color("#c9a878")
const DOOR_COLOR := Color("#e0b25a")
const GATE_COLOR := Color("#9a6a3a")
const LOT_OUTLINE := Color("#a8905a")
const YARD_COLOR := Color("#3b3a2e")
const FURN_COLOR := Color("#c8b48f")
const FURN_EDGE := Color("#e8d7b2")
const CLUE_COLOR := Color("#d98b45")
const ROOM_COLORS := {
	"bed": Color("#9c8468"), "hall": Color("#cbb997"), "store": Color("#8d9a6f"),
	"kitchen": Color("#bdd0b0"), "account": Color("#a8c0d0"), "yard": Color("#3b3a2e"),
	"shop": Color("#b99aa6"), "class": Color("#9dbacd"), "mill": Color("#b5a878"),
	"toilet": Color("#9aa8a8"),
}

## A1 家具检视文本。只写看到什么（story.md「写作纪律」，BUILD-A1 §5）：
## 磨坊没有暗龛；账桌摆假《水簿》；石磨上的字不点破「一九五七」（那是 A5 回读的线，A1 不能剧透）。
## key = 房子 id；value = 家具名 → 文本。缺省退回中性占位描述。
##
## ⚠️ value 有两种形态（2026-11-24 L4 线加）：
##   String      → 所有年代通用（一句话对一个年代）。
##   Dictionary  → **按年字典** {年份(int): 文案}：该年专用，优先于通用串；
##                  该年取不到时回退字典里的 "default" 通用键，再取不到才退占位描述。
##                  （market 一栋楼两态共用：2001 在建工地 / 2026 营业超市 ⇒ 必须按年写。）
## ⚠️ 键一律是家具的**中文 name**（不是 short、不是 id）——改名会静默退成占位句。
## 取值逻辑见 hotspots() 里的 _clue_text()。
const CLUE_TEXTS := {
	"mill_a1": {
		"账桌": "一本硬壳账簿摊在柜台上。纸很好，字极整齐。最后一页写着：收粮 三石。",
		"石磨": "石磨靠着大厅西墙。上磨盘边缘凿着一圈字，笔画被谷粒磨得发亮，看不真切。",
		"老井": "院子最南边压着一块木板，木板上又盖了一层土。踩上去是空的。",
	},
	"lu_house": {
		"旧木箱": "一只旧木箱。箱角包着铜皮，盖子没上锁，留着常开常合的手印。",
	},
	"zhou_house": {
		"小桌": "一张小桌贴着北墙。桌上一只粗碗，水还是满的。抽屉留着一道缝，里面像是纸角。",
	},
	"mill_a2": {
		"墙基暗龛": "东数第三块砖，灰缝是新的。按了一下，砖往里陷了半分。",
		"账桌": "同一本账簿，续了二十五年。字还是那么整齐。二月那页多出一行：未告陆家。三月那页夹着半张对折的纸，只剩上半截：……疑非陆万山……今夜去老井……西墙那块砖比别处新一截，敲上去是空的。",
		"石磨": "石磨靠大厅西墙。上磨盘刻着一行字：沈氏丰源。底下一行小字，被谷粒磨得看不太清。",
		"老井": "院子最南边那块地面比别处低半寸，插着一根界桩。桩上的字新刻的。桩边往下探半尺是空的，喊一声，回声不像一个井。",
	},
	"shen_a2": {
		"书桌": "书桌上摊着一本账，墨迹还是湿的。桌角压着一把算盘，有一颗子拨了一半。",
	},
	"zhou_a2": {
		"小桌": "小桌贴北墙，抽屉半开，露出一角纸，边都卷了。",
	},
	# ---- A3 1976：粮站改建那年。只写看到什么，不写意味着什么 ----
	"school": {
		"捐建牌匾": "牌匾四个字：捐资兴学。落款是沈明远。牌子背面有一行被擦掉的铅笔字，压痕还在——由建国经手。",
		"公告板": "公告板玻璃罩着三张纸。最上面那张是拆迁公告，落款「沈氏物业」，日期是下个月。下头那张被撕掉一半，只剩「补偿」两个字。",
		"旧挂钟": "挂钟停在三点零五分，秒针还在原处抖。钟面玻璃有一道裂纹，裂痕里积着灰。",
		"荣誉榜": "玻璃柜里贴着历年三好学生名单。最早那张纸已经发黄，字是毛笔写的；最新那张只贴了一半，剩下半张空着。",
		"课程表": "课程表用图钉按在墙上，边角卷起来。周一到周五排得满，周末两格空着，铅笔写着两个字：「补课」。",
	},
	"mill_a3": {
		"墙基暗龛": "墙基里凿出一个方龛，空的。龛底往下陷了半寸，是一圈油布压出来的印子。",
		"账桌": "同一本账簿还摊在桌上。纸发脆了，边角卷起来。最后几页空着，一个字也没有。西墙那块砖比别处新一截，敲上去是空的。",
		"弃置石磨": "上磨盘卸下来靠在晒谷场角落，边缘凿着一圈字：沈氏丰源·一九五七。底下一行小字磨平了。",
		"老井": "晒谷场正中那片地面比周围低一点，铺着水泥。边上一道没抹完的缝，能看见底下的石板角。",
		"水泥封层": "水泥是三层。最上一层颜色新，底下两层缝里嵌着碎石灰。缝隙走向朝着场子西南。村东头别人家刚浇的地基，只有一层。",
		"木跳板+记码牌": "验粮台下垫着木跳板，板面踩出一层包浆。跳板上钉一块记码牌，红漆工号划到最后一格就停了——那一格只写了两个字：方、石。此后再没添过。",
	},
	"shen_a3": {
		"蜂窝煤炉": "灶间角落摆着蜂窝煤炉，炉膛里还有半块没烧透的煤。煤饼上印着「县煤建」三个字。",
	},
	"lu_a3": {
		"堂屋地基痕迹": "荒草里有一圈比周围硬的地，踩上去是夯过的。四边成直角，中间空着。",
	},
	"zhou_a3": {
		"账桌": "一张账桌，桌角磨圆了。桌下抽屉被抽走了一只，只剩右边的。",
	},
	# ---- A4 2001：路开始取直，粮站拆，超市在建。时间线已到，可点破「一九五七」----
	"shen_a4": {
		"蜂窝煤炉": "灶间的蜂窝煤炉还在，炉身熏得发黑。旁边立着一只液化气罐，接口上的塑料封条还没拆。",
		"账桌": "账桌上摊着一份地质勘察报告，纸还是新的。结论那一栏是钢笔字：地下有暗河，不宜大开挖。桩位一栏的坐标被铅笔改过两回，擦得纸面起了毛。",
		"保险柜": "铁皮保险柜，长边贴着东墙，柜门的漆掉了两块。柜脚底下压着半张撕剩的复写纸，蓝印子还在。",
	},
	# ---- A4 2001 / A5 2026：market 一栋楼两态（A4 在建工地 / A5 营业超市）——
	# 同一栋房子两个年代共用同一份数据 ⇒ 文案必须按年分版（键 = 年份 int）。
	"market": {
		"文件柜": {
			2001: "文件柜的玻璃门里塞着牛皮纸档案袋。最上面一袋是「土地登记表（第二联）」，前手栏印着：原业主 周氏，光绪二十六年立契。底下压着的地质勘察报告，「地下有暗河」那句被人用圆珠笔圈了两道。",
			2026: "文件柜搬进了超市的办公室，柜门上的玻璃换过一块新的，划痕是新的。柜里只剩一个牛皮纸档案袋，袋口用棉线绕着扎过，绕线的地方已经发黑。袋子上写着：土地登记表（第二联）。纸边发黄卷起来，前手栏还是那一行：原业主 周氏，光绪二十六年立契。柜底压着那份地质勘察报告，圆珠笔圈过两道的地方已经褪成很淡的蓝。",
		},
		"上磨盘": {
			2001: "工地铁皮围挡里头，上磨盘斜靠在砖堆上，磨眼堵着一团干水泥。盘沿凿的一圈字看得清：沈氏丰源·一九五七，字口里嵌着石灰。",
			2026: "上磨盘搬进了超市门厅，平放在一座砖砌的水泥台上，台上压着一块透明板，四角用螺丝拧着。磨眼里的干水泥被掏干净了，掏过的那一圈比别处浅。盘沿凿的那行字擦得发亮，看得清清楚楚：沈氏丰源·一九五七。",
		},
	},
	"zhou_a4": {
		"保险柜": "卧室西南角蹲着一只半人高的保险柜，黑漆起皮。钥匙插在锁孔里，没转。柜顶压着一沓裁齐的纸，纸边齐得像拿尺比着裁的。",
		"账桌": "账桌是老的，桌沿给手臂磨出一条凹。抽屉拉开，里头是空的；抽屉底板却比侧板厚出一指。",
	},
	# ---- A5 2026：铁证链。同样只写看到什么 ----
	"toyshop": {
		"招牌小字": "招牌的漆重做过，底下一行小字没重做，笔画里全是灰。凑近看是：本店由沈氏物业出租。",
		"账柜": "账柜漆成深绿，柜门上钉着一块褪色的价目表，边角翘了起来。柜台下的抽屉推到一半就卡住，露着一道缝。",
	},
	# ⚠️ 这里**不再有 school 条目**：L3 已把 school 的「「周」界碑」家具撤掉。
	#    界碑本体（世界地标）也于 2026-11-26 按用户拍板删除（界碑删除线）——
	#    数据、贴图入口、叙事、资产清单一起撤了，school 不挂界碑，别在这里补。
	# ----
	# 2026-11-30 补探索密度：原来 shen_a1 / shen_a5 / zheng_a4 / lu_a2 四栋
	# clue 家具数都是 0，走进去一间房都没有可检视的东西。每栋只挑 2~5 件，
	# 一律「只写看到什么」，不给结论、不点破年代因果。
	"shen_a1": {
		"祖宗牌位": "牌位前供着两碗饭，筷子架在碗沿上。牌位底座侧面刻着一行小字：光绪二十六年立。",
		"书桌": "书桌上摊着一张地契草稿，墨还没干透。纸角画着一口井，位置和老井对得上。",
		"灶台": "灶台上吊着一块腌肉，锅盖扣着。灶膛里的灰是新的，拨开能看见没烧透的木炭。",
	},
	"lu_a2": {
		"八仙桌": "八仙桌摆在当间，四条长凳缺了一条。桌面有一圈烫疤，像是长期放着一只铁壶。",
		"灶台": "灶台上摆着两只碗，碗底的饭已经干硬。灶膛是冷的，灰面上落了一层土。",
	},
	"zheng_a4": {
		"彩电柜": "电视上盖着钩花布，布上压着一张全家福。照片背面用钢笔写着：二〇〇〇，小学奠基。",
		"书桌": "书桌玻璃板下压着成绩单和一张招聘启事。启事被剪掉一半，剩下的那半印着「沈氏物业」。",
		"储物柜": "储物柜顶上摞着两只纸箱，胶带封过两层。箱面写着「杂物 别扔」。柜门下沿磨掉了一块漆。",
	},
	"shen_a5": {
		"牌位": "中堂条案上供着三块牌位，前头一只香炉，香灰是平的一层，看不出最近点过。最右那块背面贴着一张纸条，圆珠笔写着两个字：别动。",
		"书桌": "书桌上摊着一卷图纸，压着一只玻璃镇纸。图纸右上角盖着方章：沈氏物业。抽屉拉开一条缝，里头塞着一摞信封，最上面那只的收件人栏是空的。",
		"双人床": "靠墙那张床，床板侧面用刀刻过一排字：一九五七，别忘。刻痕里积着灰，比木色深。",
		"酒坛": "五只酒坛沿墙排开，坛口都封着红布。最里面那只的布被揭开过一角，坛里没有酒味，是纸的味道。",
		"货架": "货架上层的纸箱里是一沓旧账本，封皮印着「丰源」两个字，纸脆得一碰掉渣。下层塞着几卷电线，标签上写着：小学旧线。",
	},
}

static var _by_id: Dictionary = {}


## 读 houses_data.json → {id: house}，缓存。
static func load_all() -> Dictionary:
	if not _by_id.is_empty():
		return _by_id
	var f := FileAccess.open(DATA_PATH, FileAccess.READ)
	if f == null:
		push_error("读不到房子数据：%s" % DATA_PATH)
		return {}
	var raw := f.get_as_text()
	f.close()
	var parsed: Variant = JSON.parse_string(raw)
	if parsed == null or typeof(parsed) != TYPE_ARRAY:
		push_error("房子数据不是合法 JSON 数组：%s" % DATA_PATH)
		return {}
	for hs in parsed:
		var hd: Dictionary = hs
		_by_id[String(hd.get("id", ""))] = hd
	return _by_id


## 取一栋房子的**当前状态**数据。渲染 / 碰撞 / 检视 / 家具一律从这里拿，别各自判状态。
static func house(id: String) -> Dictionary:
	var d: Dictionary = load_all().get(id, {})
	if d.is_empty():
		return d
	return _state_variant(d)


## 两态房子（磨坊 a3）：数据侧只写「差异」，不复制第二份记录。
##   "open_when":    "<证据键>"      这条证据收集之后，房子回到数据本来的样子（开放态）
##   "sealed_walls": [[x,y],...]     证据未收集之前，这几格是**墙**（封死、看不出有洞）
## ⇒ 未收集：返回副本，多一个 "sealed" 键（= sealed_walls）；已收集：副本里没有 "sealed"。
## ⚠️ 其余键（wings / lot / rooms / partitions / doors / gate / furniture）两态是**同一份对象**，
##    唯一的差异就是这几格 —— 所以调用方一律从这里拿数据，不要散着判「证据收没收集」。
static func _state_variant(d: Dictionary) -> Dictionary:
	var sealed: Array = d.get("sealed_walls", [])
	if sealed.is_empty():
		return d
	var v := d.duplicate(false)
	if _sealed_now(d):
		v["sealed"] = sealed
	else:
		v.erase("sealed")
	return v


## 现在是不是「封着」的：open_when 的证据还没收集（没有 sealed_walls 的房子恒 false）。
static func _sealed_now(d: Dictionary) -> bool:
	if (d.get("sealed_walls", []) as Array).is_empty():
		return false
	var cond := String(d.get("open_when", ""))
	return cond == "" or not EvidenceStore.is_collected(cond)


## 封墙格（**绝对格坐标**，与 wings / lot / demolished 同口径）。开放态返回空数组。
static func sealed_cells(data: Dictionary) -> Array:
	var out: Array = []
	for c in data.get("sealed", []):
		var ca: Array = c
		out.append(Vector2i(int(ca[0]), int(ca[1])))
	return out


## 残屋（只剩地基与断墙、没有屋顶）：数据标记 "roofless": true（全库仅 lu_a3）。
## 占地内**不算室内** ⇒ 不触发室内视图 / 黑幕；墙照旧挡人（solid_rects 不变）。
static func is_roofless(data: Dictionary) -> bool:
	return bool(data.get("roofless", false))


## 抄 gen_all_houses.py 的 build_grid()：lot 范围内的字符网格。
## '#' 墙 / '.' 室内地面 / 'D' 房门 / 'G' 院门 / ' ' 院子空地。
static func grid_of(data: Dictionary) -> Array:
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var x0 := int(lot[0])
	var y0 := int(lot[1])
	var x1 := int(lot[2])
	var y1 := int(lot[3])

	var interior := {}
	for w in data.get("wings", []):
		var wx := int(w[0])
		var wy := int(w[1])
		var ww := int(w[2])
		var wh := int(w[3])
		for j in range(wy + 1, wy + wh - 1):
			for i in range(wx + 1, wx + ww - 1):
				interior[Vector2i(i, j)] = true

	# 「四邻有室内格」= 墙，墙角天然缺一格（gen_all_houses.py 已验证的规则）
	var is_wall := func(i: int, j: int) -> bool:
		if interior.has(Vector2i(i, j)):
			return false
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if interior.has(Vector2i(i + d.x, j + d.y)):
				return true
		return false

	var part := {}
	for p in data.get("partitions", []):
		var px1 := int(p[0])
		var py1 := int(p[1])
		var px2 := int(p[2])
		var py2 := int(p[3])
		if px1 == px2:
			for j in range(min(py1, py2), max(py1, py2) + 1):
				part[Vector2i(px1, j)] = true
		else:
			for i in range(min(px1, px2), max(px1, px2) + 1):
				part[Vector2i(i, py1)] = true

	var dset := {}
	for d in data.get("doors", []):
		dset[Vector2i(int(d[0]), int(d[1]))] = true
	var gset := {}
	for g in data.get("gate", []):
		gset[Vector2i(int(g[0]), int(g[1]))] = true

	# 合拢态的封墙格（house-variants §B）：按「封死的隔断」处理 ⇒ 这格是 '#'，
	# 挡人、有碰撞、也进 wall_render_cells（D1「逐格相等」照样成立）。
	# ⚠️ 只往 part 里塞，**不动 interior 集合**：四周真墙的墙向分类仍按「洞还开着」算，
	#    两态之间不会出现整排墙由全高翻半高（见 _classify_walls）。
	for sc in sealed_cells(data):
		part[sc] = true

	var rows: Array = []
	for j in range(y0, y1 + 1):
		var row := ""
		for i in range(x0, x1 + 1):
			var c := Vector2i(i, j)
			if gset.has(c):
				row += "G"
			elif dset.has(c):
				row += "D"
			elif part.has(c) or is_wall.call(i, j):
				row += "#"
			elif interior.has(c):
				row += "."
			else:
				row += " "
		rows.append(row)
	return rows


## 拆墙表命中判定（单一真源）。
## demolished 里的坐标是**绝对格坐标**（与 lot / wings 一致），不是 grid_of() 数组下标。
## 同一个格子同时被画和挡，判据必须只有这一处 —— 否则「看得见/走得进」迟早会错位。
static func is_demolished(data: Dictionary, cell: Vector2i) -> bool:
	var out := false
	for d in data.get("demolished", []):
		var da: Array = d
		if int(da[0]) == cell.x and int(da[1]) == cell.y:
			out = true
			break
	return out


## 墙体 → 世界坐标 Rect2 列表（逐格；门洞处无矩形；拆墙格无矩形；lot 边界不做阻挡）。
## pos = lot 左上角在世界里的像素坐标。
static func solid_rects(data: Dictionary, pos: Vector2) -> Array:
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var x0 := int(lot[0])
	var y0 := int(lot[1])
	var grid := grid_of(data)
	var out: Array = []
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			if row[i] == "#":
				# 拆掉的墙：画面上没有 ⇒ 碰撞上也没有（与 wall_render_cells 同源）
				if is_demolished(data, Vector2i(x0 + i, y0 + j)):
					continue
				out.append(Rect2(
					pos.x + float(x0 + i) * TILE,
					pos.y + float(y0 + j) * TILE,
					TILE, TILE))
	return out


## ---- 渲染专用：墙向分类器（DECIDE D3 / house-spec §4.5.2）----
##
## 观察者在东南方向，于是：
##   墙的**室内侧**朝南/朝东 → 这个内侧面朝向观察者 → 看得见 → 画全高（32px）
##   墙的**室内侧**朝北/朝西 → 内侧面背着观察者 → 只看得到墙顶 → 画矮墙（16px）
## 即：北墙/西墙全高，东墙/南墙半高。四面画满会把整个室内盖住（§4.5.2）。
##
## ⚠️ 拆墙格（demolished）在分类器开头就整格剔除 ⇒ 这里返回的格集合与
##    solid_rects() 返回的格集合**逐格相等**（门禁 D1 的根本约束）。
## ⚠️ 分类器不假设矩形：任意 wings 形状、任意 partitions 都吃得住。
##
## 返回 [{cell: Vector2i, height: float}]（格子坐标 + 该格墙高），按格给，不合并。
## 结果按「房子 id + 状态」缓存（拆墙表不会在运行时变；封墙格随证据变 ⇒ 键里带状态）。
static var _wall_cache: Dictionary = {}

const WALL_CLASS_FULL := 1
const WALL_CLASS_HALF := 2
const WALL_CLASS_UNKNOWN := 0


static func wall_render_cells(data: Dictionary, pos: Vector2) -> Array:
	var sid := String(data.get("id", ""))
	# 缓存键 = id + 封墙格数：磨坊两态的格集合不同（合拢态多那几格），只按 id 缓存会串态。
	var ck := "%s|%d" % [sid, sealed_cells(data).size()]
	var cells: Array = _wall_cache.get(ck, [])
	if cells.is_empty():
		cells = _classify_walls(data)
		_wall_cache[ck] = cells
	var out: Array = []
	for c in cells:
		var cd: Dictionary = c
		var cell: Vector2i = cd["cell"]
		out.append({
			"cell": cell,
			"rect": Rect2(
				pos.x + float(cell.x) * TILE,
				pos.y + float(cell.y) * TILE,
				TILE, TILE),
			"height": float(cd["height"]),
		})
	return out


## 逐格判墙向 → 每格墙高。
## ⚠️ 坐标系：格子坐标是**绝对格坐标**（与 lot / wings / demolished 一致，
##    不是 grid_of() 返回数组里的相对下标）。lot 不从 (0,0) 起时两者会差一截。
static func _classify_walls(data: Dictionary) -> Array:
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var x0 := int(lot[0])
	var y0 := int(lot[1])
	var grid := grid_of(data)

	var interior := {}
	var walls := {}
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			var c := Vector2i(x0 + i, y0 + j)
			if row[i] == ".":
				interior[c] = true
			elif row[i] == "#":
				walls[c] = true

	# 拆墙格在进入分类器之前就整格抹掉：它既不参与墙向判定，也不产出 render cell。
	# 这样 solid_rects() 与 wall_render_cells() 的格集合天然逐格相等（门禁 D1）。
	for c in walls.keys():
		if is_demolished(data, c):
			walls.erase(c)

	# 封墙格（合拢态）同理先从 walls 里摘出来，但**留下来当「室内」**给邻居判墙向用：
	# 洞还在 ⇒ 它四周的真墙（西外墙 / 东隔断）分类与开放态逐格相同，不会整排翻半高。
	# 摘出来的这几格最后单独按「全高」补回 render cell（见函数末尾）。
	var sealed := sealed_cells(data)
	var sealed_set := {}
	for c in sealed:
		sealed_set[c] = true
		interior[c] = true
		walls.erase(c)

	# 第一步：直接判 —— 看这格墙的哪一侧挨着室内
	var cls := {}
	for c in walls.keys():
		cls[c] = _wall_class_direct(c, interior)

	# 第二步：角上的格子（四邻都不是室内）继承相邻墙格。
	# 「有全高就全高」是物理直觉：隔断的南端头朝着观察者 → 全高。
	for _pass in 6:
		var changed := false
		for c in walls.keys():
			if int(cls[c]) != WALL_CLASS_UNKNOWN:
				continue
			var v := _wall_class_inherit(c, walls, cls)
			if v != WALL_CLASS_UNKNOWN:
				cls[c] = v
				changed = true
		if not changed:
			break

	# （旧的「第三步 demolished → WALL_CLASS_HALF」已删：拆墙格在 :329 就整格消失了，
	#   半高是南墙/东墙的正常分类，不再兼职拆墙标记。）

	var out: Array = []
	for c in walls.keys():
		var k := int(cls[c])
		if k == WALL_CLASS_UNKNOWN:
			k = WALL_CLASS_FULL
		out.append({
			"cell": c,
			"height": WALL_FULL if k == WALL_CLASS_FULL else WALL_HALF,
		})
	# 封墙格：一律全高（它是一整堵墙，不是「看得到墙顶」的半高墙），且不参与上面的
	# 墙向分类 —— 相邻真墙的分类因此与「洞还开着」时逐格相同。
	for c in sealed:
		if not sealed_set.has(c):
			continue
		out.append({"cell": c, "height": WALL_FULL})
	return out


## 室内在东/南 → 内侧面朝东南 → 全高；室内在北/西 → 半高。
static func _wall_class_direct(c: Vector2i, interior: Dictionary) -> int:
	if interior.has(c + Vector2i(0, 1)) or interior.has(c + Vector2i(1, 0)):
		return WALL_CLASS_FULL
	if interior.has(c + Vector2i(0, -1)) or interior.has(c + Vector2i(-1, 0)):
		return WALL_CLASS_HALF
	return WALL_CLASS_UNKNOWN


## 角格继承：任一相邻墙格是全高 → 全高；否则任一半高 → 半高。
static func _wall_class_inherit(c: Vector2i, walls: Dictionary, cls: Dictionary) -> int:
	var has_full := false
	var has_half := false
	for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var dd: Vector2i = d
		if not walls.has(dd):
			continue
		var v := int(cls[dd])
		if v == WALL_CLASS_FULL:
			has_full = true
		elif v == WALL_CLASS_HALF:
			has_half = true
	if has_full:
		return WALL_CLASS_FULL
	if has_half:
		return WALL_CLASS_HALF
	return WALL_CLASS_UNKNOWN


## a) solid_rects() 只返回墙（'#'）→ 碰撞用
## b) door_rects()  返回门洞格（'D'/'G'）→ 只画颜色、不参与碰撞
static func door_rects(data: Dictionary, pos: Vector2) -> Array:
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var x0 := int(lot[0])
	var y0 := int(lot[1])
	var grid := grid_of(data)
	var out: Array = []
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			var ch := row[i]
			if ch == "D" or ch == "G":
				out.append({
					"rect": Rect2(
						pos.x + float(x0 + i) * TILE,
						pos.y + float(y0 + j) * TILE,
						TILE, TILE),
					"gate": ch == "G",
				})
	return out


## furniture 里 clue=true 的 → 检视点（家具矩形中心，reach 68）。
## ⚠️ 只生成**落在房子 lot 内**的家具。
##    磨坊院里那口「老井」**在** lot 内（mill_a1/mill_a2 的 rect [6,12,1,1] 落在 lot
##    [0,0,17,12]，mill_a3 落在 [0,0,17,16]）⇒ 它是真的家具热点，证物档案里是
##    独立的「mill::老井」卡；它和 frames.json 里手写的**世界老井**是同一口井的两个位置，
##    标题靠下面的「· 院里」后缀区分，见下方 title 逻辑。
## year = 帧的年代（由 scripts/frame_data.gd 传入）。同一栋房子两个年代共用一份数据
##    （market：2001 在建工地 / 2026 营业超市）⇒ 文案按年取值，见 _clue_text()。
static func hotspots(data: Dictionary, pos: Vector2, year: int = 0) -> Array:
	var texts: Dictionary = CLUE_TEXTS.get(String(data.get("id", "")), {})
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var out: Array = []
	for f in data.get("furniture", []):
		var fd: Dictionary = f
		# 条件渲染：hidden_until 指向的证物还没收集 → 这件家具此刻不存在（不可检视）。
		if fd.has("hidden_until") and not EvidenceStore.is_collected(String(fd["hidden_until"])):
			continue
		if not bool(fd.get("clue", false)):
			continue
		var r: Array = fd.get("rect", [0, 0, 1, 1])
		# 家具矩形必须整个落在 lot 格范围内（lot = [x0,y0,x1,y1]，含两端）
		if int(r[0]) < int(lot[0]) or int(r[1]) < int(lot[1]) \
				or int(r[0]) + int(r[2]) - 1 > int(lot[2]) \
				or int(r[1]) + int(r[3]) - 1 > int(lot[3]):
			continue
		var cx := pos.x + (float(r[0]) + float(r[2]) * 0.5) * TILE
		var cy := pos.y + (float(r[1]) + float(r[3]) * 0.5) * TILE
		var name := String(fd.get("name", "家具"))
		# 与手写地标同名时加房子前缀，避免玩家在 A1/A2 看到两条同名「老井」
		# （磨坊数据里的「老井」是磨坊院内的井位，不是村中那口老井）
		var title := name
		if name == "老井":
			title = "%s · 院里" % String(data.get("name", "")).split("·")[0].strip_edges()
		out.append({
			"pos": Vector2(cx, cy),
			"title": title,
			"text": _clue_text(texts, name, year),
			"reach": 68.0,
			# 证物存档线用：唯一键 = house_id::家具名，来源标签 = 房子名 · 年份。
			# 纯附加字段，下游（hud / greybox_check）只读 pos/reach/title/text，不受影响。
			"house_id": String(data.get("id", "")),
			"furniture": name,
			"house_name": String(data.get("name", "")),
		})
	return out


## 从 CLUE_TEXTS[house_id] 里取某件家具在某年的检视文本。
##   1) value 是 String      → 所有年代通用，直接用。
##   2) value 是 Dictionary  → 按年字典：先取该年（year）的文案；
##      该年没有就回退字典里的通用键 "default"；再没有就退占位句。
##   3) 取不到（没有这个 key）→ 占位句「「X」立在这里。」。
## year = 0（调用方没传年代）时按年字典取不到 0 号键 ⇒ 退 "default" ⇒ 再退占位句。
static func _clue_text(texts: Dictionary, name: String, year: int) -> String:
	var placeholder := "「%s」立在这里。" % name
	if not texts.has(name):
		return placeholder
	var v: Variant = texts[name]
	if typeof(v) == TYPE_STRING:
		return String(v)
	if typeof(v) == TYPE_DICTIONARY:
		var by_year: Dictionary = v
		if by_year.has(year):
			return String(by_year[year])
		if by_year.has("default"):
			return String(by_year["default"])
		return placeholder
	return placeholder


## 渲染辅助：lot 矩形（世界坐标）。
static func lot_rect(data: Dictionary, pos: Vector2) -> Rect2:
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	return Rect2(pos.x, pos.y,
		float(lot[2] - lot[0] + 1) * TILE, float(lot[3] - lot[1] + 1) * TILE)


## 渲染辅助：房间矩形列表（每项 {rect, color_key, name}）。
static func room_rects(data: Dictionary, pos: Vector2) -> Array:
	var out: Array = []
	for room in data.get("rooms", []):
		var r: Array = room
		var rx0 := int(r[0])
		var ry0 := int(r[1])
		var rx1 := int(r[2])
		var ry1 := int(r[3])
		var ck := String(r[5]) if r.size() > 5 else "hall"
		out.append({
			"rect": Rect2(
				pos.x + float(rx0) * TILE, pos.y + float(ry0) * TILE,
				float(rx1 - rx0 + 1) * TILE, float(ry1 - ry0 + 1) * TILE),
			"color_key": ck,
			"name": String(r[4]),
		})
	return out


## 纯地面贴花：**画在地面上、玩家本来就该踩过去**的家具（2026-12-01 用户实测
## 「学校操场还是实体，无法穿过」的真因）。
##
## 操场房间 [1,19,36,28] 里有 56 件 1×1 的「跑道」贴花（像素格逐格拼出的体育场形跑道），
## 家具一律参与碰撞 ⇒ 整条跑道变成 56 个实体块，操场走不进去。跑道不是障碍物，
## 它和「地砖」一样是画上去的图案。
##
## ⚠️ 只在这里标记，**不从这里删掉矩形**：furniture_rects() 同时供 world_view 绘制、
##    hotspots / yard_entry 等只读用途使用；删了贴图就整条消失。碰撞侧
##    （timeline.gd 的 _furniture_layers）按 solid=false 跳过即可。
## ⚠️ 键同时匹配 name 与 short（furniture_rects 的 name 取的是 short）。
## 只收「平铺在地面的图案件」：升旗台 / 旗杆 / 主席台 / 剪彩台 / 花篮 / 标语牌都是立着的
## 实物，照旧挡人（操场里它们必须还是实体）。
const FURN_NO_SOLID := {
	"跑道": true,
}


## 渲染辅助：家具矩形列表（每项 {rect, name, clue, solid}）。
## solid=false ⇒ 纯地面贴花：照画，但不参与碰撞（见 FURN_NO_SOLID）。
static func furniture_rects(data: Dictionary, pos: Vector2) -> Array:
	var out: Array = []
	for f in data.get("furniture", []):
		var fd: Dictionary = f
		# 条件渲染：hidden_until 指向的证物还没收集 → 不画、也不参与碰撞（不挡路）。
		if fd.has("hidden_until") and not EvidenceStore.is_collected(String(fd["hidden_until"])):
			continue
		var r: Array = fd.get("rect", [0, 0, 1, 1])
		var nm := String(fd.get("short", fd.get("name", "")))
		var full := String(fd.get("name", ""))
		out.append({
			"rect": Rect2(
				pos.x + float(r[0]) * TILE, pos.y + float(r[1]) * TILE,
				float(r[2]) * TILE, float(r[3]) * TILE),
			"name": nm,
			"clue": bool(fd.get("clue", false)),
			# 地面贴花（跑道）⇒ false：画得出来、走得过去（timeline 的碰撞层跳过）。
			"solid": not (FURN_NO_SOLID.has(nm) or FURN_NO_SOLID.has(full)),
		})
	return out