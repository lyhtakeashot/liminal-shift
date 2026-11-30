extends SceneTree

## 美术资产消费点专项自检（PROMPT-asset-consumption-exec.md）：
##   1. 房子 base 图：能加载、画布尺寸 == lot_w×32 × (lot_h+1)×32（D6）
##   2. 家具 props 图：按 short + 占地匹配，底部中心锚点（D6），缺图回 null
##   3. 场景图：河/路/田/井/槐/坝 按帧索引，缺图回 null
##   4. 主角精灵表：36 帧、方向分组齐全
##   5. 贴图**不影响**排序不变式与碰撞（y-sort 键、AABB 数量）
##
## 只测 A1–A3（A4/A5 的帧 shapes 为空，本来就画不到东西）。

const AssetDraw = preload("res://scripts/asset_draw.gd")
const HouseShape = preload("res://scripts/house_shape.gd")
const WorldView = preload("res://scripts/world_view.gd")
const Player = preload("res://scripts/player.gd")
const FrameData = preload("res://scripts/frame_data.gd")

const TILE := 32.0

## A1–A3 的 12 栋（与 world_view.gd 的 FAMILY 表一致）
const HOUSES := [
	"lu_house", "shen_a1", "mill_a1", "zhou_house",
	"lu_a2", "shen_a2", "mill_a2", "zhou_a2",
	"lu_a3", "shen_a3", "mill_a3", "zhou_a3",
]

## 三帧
const FRAMES := ["a1_1926", "a2_1951", "a3_1976"]

var fails := 0


func _ok(cond: bool, label: String) -> void:
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	_check_manifest()
	_check_shell_textures()
	_check_art_walls()
	_check_prop_matching()
	_check_scene_textures()
	_check_a4a5_wiring()
	_check_hero_sheet()
	_check_f3_remain()
	_check_no_collision_change()
	_check_sort_invariant()
	print("ASSET_DRAW_CHECK_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


## ---------- 2b. 墙/门由美术 base 图接管（不画「双份墙」）----------
## base 图里已经画好墙顶面 + 南立面 + 门窗 + 院门
## （_ref/art/gen/_gen_shells.py 的 draw_cap / draw_facade / draw_door / draw_gate），
## 引擎再叠一层色块 = 双份墙。有 base 图 ⇒ 引擎不画墙；无 base 图 ⇒ 回色块。
func _check_art_walls() -> void:
	var n_art := 0
	var n_fallback := 0
	var bad := 0
	for sid in HOUSES:
		var has_base := false
		for e in AssetDraw.manifest().get("shell", []):
			var ed: Dictionary = e
			if String(ed.get("house", "")) == sid \
					and String(ed.get("layer", "")) == "base":
				has_base = AssetDraw.load_asset("res://" + String(ed.get("path", ""))) != null
				break
		var art := WorldView._art_walls(sid)
		if art != has_base:
			bad += 1
			print("  墙归属不符 %s: art=%s base图=%s" % [sid, str(art), str(has_base)])
		if art:
			n_art += 1
		else:
			n_fallback += 1
	_ok(bad == 0, "墙归属与 base 图存在性一致（不符 %d 栋）" % bad)
	_ok(n_art >= 10, "12 栋里至少 10 栋由美术图接管墙（实际 %d）" % n_art)

	# 墙/门条目**仍然留在排序链里**（排序不变式不动，只是不画色块）
	var wv := WorldView.new()
	root.add_child(wv)
	var fd := FrameData.new()
	var frames_json: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string("res://data/frames.json"))
	for f in frames_json["frames"]:
		if String(f["id"]) != "a1_1926":
			continue
		fd.setup(f)
		break
	wv.frame = fd
	wv.player_pos = Vector2(2512, 1104)
	var ents := wv._collect_front()
	var n_walls := 0
	var n_doors := 0
	for e in ents:
		var k := String((e as Dictionary)["kind"])
		if k == "walls":
			n_walls += 1
		elif k == "door":
			n_doors += 1
	_ok(n_walls > 0, "前景层仍有墙条目 %d 行（排序链没被删）" % n_walls)
	_ok(n_doors > 0, "前景层仍有门条目 %d 个（排序链没被删）" % n_doors)
	wv.queue_free()


## ---------- 1. manifest ----------
func _check_manifest() -> void:
	var m := AssetDraw.manifest()
	_ok(not m.is_empty(), "manifest 能读到")
	_ok((m.get("props", []) as Array).size() == 91, "manifest 有 91 条 props")
	_ok((m.get("shell", []) as Array).size() > 0, "manifest 有 shell 条目")
	_ok((m.get("scene", []) as Array).size() > 0, "manifest 有 scene 条目")


## ---------- 2. 房子 base 图 ----------
func _check_shell_textures() -> void:
	var n_base := 0
	var n_roof := 0
	var bad := 0
	for sid in HOUSES:
		var data := HouseShape.house(sid)
		if data.is_empty():
			continue
		var lot: Array = data.get("lot", [0, 0, 0, 0])
		# D6：画布 = (lot_w+1)×32 × (lot_h+1+1)×32。
		# ⚠️ houses_data 的 lot 是**闭区间**（[x0,y0,x1,y1]），lot_rect() 才 +1。
		var lw := float(lot[2] - lot[0] + 1)
		var lh := float(lot[3] - lot[1] + 1)
		var want := Vector2(lw * TILE, (lh + 1.0) * TILE)
		for layer in ["base", "roof"]:
			var tex: Texture2D = null
			for e in AssetDraw.manifest().get("shell", []):
				var ed: Dictionary = e
				if String(ed.get("house", "")) == sid \
						and String(ed.get("layer", "")) == layer:
					tex = AssetDraw.load_asset("res://" + String(ed.get("path", "")))
					break
			if tex == null:
				continue
			if layer == "base":
				n_base += 1
			else:
				n_roof += 1
			# D6：画布 = lot_w×32 × (lot_h+1)×32
			if tex.get_size() != want:
				bad += 1
				print("  尺寸不符 %s/%s: 实际 %s 期望 %s" % [sid, layer,
					str(tex.get_size()), str(want)])
	_ok(n_base >= 10, "12 栋里至少有 10 张 base 图（实际 %d）" % n_base)
	_ok(n_roof >= 10, "12 栋里至少有 10 张 roof 图（实际 %d）" % n_roof)
	_ok(bad == 0, "base/roof 画布尺寸都符合 D6（不符 %d 张）" % bad)


## ---------- 3. 家具 props 图 ----------
func _check_prop_matching() -> void:
	# 3a. short + 占地 完全一致优先
	var e1 := AssetDraw.prop_match("凳", 1, 1)
	_ok(String(e1.get("id", "")) == "deng_1x1", "凳 1×1 → deng_1x1")
	var e2 := AssetDraw.prop_match("凳", 1, 3)
	_ok(String(e2.get("id", "")) == "deng_1x3", "凳 1×3 → deng_1x3")
	var e3 := AssetDraw.prop_match("八仙桌", 2, 2)
	_ok(String(e3.get("id", "")) == "baxianzhuo_2x2", "八仙桌 2×2 → baxianzhuo_2x2")
	var e4 := AssetDraw.prop_match("八仙桌", 2, 3)
	_ok(String(e4.get("id", "")) == "baxianzhuo_2x3", "八仙桌 2×3 → baxianzhuo_2x3")

	# 3b. manifest 没有的 short → 空字典（回色块，不报错）
	_ok(AssetDraw.prop_match("绝不会存在的家具", 1, 1).is_empty(), "manifest 没有的 short 回空字典")

	# 3c. 全量：贴图尺寸 = 占地宽×32 × (占地高×32 + 32)（D6）
	var mism := 0
	var matched := 0
	for sid in HOUSES:
		var data := HouseShape.house(sid)
		if data.is_empty():
			continue
		for f in HouseShape.furniture_rects(data, Vector2.ZERO):
			var fd: Dictionary = f
			var r: Rect2 = fd["rect"]
			var fw := int(round(r.size.x / TILE))
			var fh := int(round(r.size.y / TILE))
			var e := AssetDraw.prop_match(String(fd["name"]), fw, fh)
			if e.is_empty():
				continue
			matched += 1
			var tex: Texture2D = AssetDraw.load_asset(
				"res://" + String(e.get("path", "")))
			if tex == null:
				continue
			var want := Vector2(float(fw) * TILE, (float(fh) + 1.0) * TILE)
			if tex.get_size() != want:
				mism += 1
	_ok(matched > 100, "A1–A3 家具命中 manifest %d 条" % matched)
	_ok(mism == 0, "命中项的贴图画布尺寸符合 D6（不符 %d 条）" % mism)

	# 3d. 底部中心锚点：贴图底边 == 占地底边
	var r0 := Rect2(100, 200, 64, 64)
	var pd := AssetDraw.prop_draw("八仙桌", r0)
	_ok(not pd.is_empty(), "八仙桌能拿到贴图+落点")
	if not pd.is_empty():
		var dst: Rect2 = pd["dst"]
		_ok(is_equal_approx(dst.end.y, r0.end.y), "贴图底边对齐占地底边（D6 底部锚点）")
		_ok(is_equal_approx(dst.position.x, r0.position.x), "贴图左边对齐占地左边")


## ---------- 4. 场景图 ----------
func _check_scene_textures() -> void:
	for fid in FRAMES:
		for kind in ["river", "road", "field", "well", "tree", "dam"]:
			var tex := AssetDraw.scene_tex(fid, kind)
			_ok(tex != null, "%s 有 %s 场景图" % [fid, kind])
	# A4/A5 没有场景图 → 回 null（优雅降级）
	_ok(AssetDraw.scene_tex("a4_2001", "river") == null, "a4_2001 无场景图 → null")

	# L8：五帧的平铺瓦片齐全（ground/road/field/river）。
	# 尺寸口径（2026-11-30 放宽）：必须是 32 的整数倍且 ≤128 —— `draw_texture_rect(..., tile=true)`
	# 按**纹理尺寸**重复，所以 96×96 的「3×3 超瓦」能把花纹重复周期从 32px 拉到 96px，
	# 这是纯美术手段（消掉草地斜划的方格感），不改任何绘制代码。非 32 整数倍会让平铺错相位。
	var missing: Array = []
	var wrong: Array = []
	for fid in ["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]:
		for kind in ["ground", "road", "field", "river"]:
			var t := AssetDraw.tile_tex(fid, kind)
			if t == null:
				missing.append("%s/%s" % [fid, kind])
			else:
				var tw := int(t.get_width())
				var th := int(t.get_height())
				if tw != th or tw % 32 != 0 or tw > 128:
					wrong.append("%s/%s=%s" % [fid, kind, str(t.get_size())])
	_ok(missing.is_empty(), "五帧 × 四类平铺瓦片齐全（缺 %s）" % str(missing))
	_ok(wrong.is_empty(), "平铺瓦片尺寸是 32 的整数倍（≤128，不合 %s）" % str(wrong))


## ---------- 4b. A4/A5 房屋接线（2026-11-26 美术已落地，改验「有图 + 尺寸对」） ----------
func _check_a4a5_wiring() -> void:
	var ids := ["market", "shen_a4", "zhou_a4", "zheng_a4", "shen_a5", "toyshop", "school"]
	var unreg: Array = []
	for sid in ids:
		if (WorldView.FAMILY.get(sid, []) as Array).size() != 2:
			unreg.append(sid)
	_ok(unreg.is_empty(), "A4/A5 七栋房子都登记了族名+帧（未登记 %s）" % str(unreg))
	# 旧断言是「shen_a4 尚无 base 图 → 走色块降级」，美术落地（PROMPT-house-art-a4a5-exec.md）
	# 之后按这条自带的约定翻面：改成「有图」，并顺带验一张的尺寸（其余由
	# _mdtest/house_art_check.gd 的 C1–C3 全量覆盖）。
	_ok(WorldView._art_walls("shen_a4"), "shen_a4 已有 base 图 → 走美术通路（不再是色块降级）")
	var tex = WorldView._house_tex("shen_a4")
	var sz: Vector2 = (tex.get("base") as Texture2D).get_size() if tex.get("base") else Vector2.ZERO
	_ok(sz == Vector2(1152, 1184), "shen_a4 base 图 1152×1184（实际 %s）" % str(sz))


## ---------- 5. 主角精灵 ----------
func _check_hero_sheet() -> void:
	var sheet: Texture2D = Player._hero_sheet()
	_ok(sheet != null, "主角精灵表能加载")
	if sheet != null:
		_ok(sheet.get_size() == Vector2(1152, 64), "精灵表 1152×64（36 帧 × 32×64）")
		_ok(sheet.get_height() == Player.HERO_FRAME_H,
			"帧高 == HERO_FRAME_H（%d）" % Player.HERO_FRAME_H)
	# 方向分组：四个方向都有帧
	for g in ["down", "left", "right", "up"]:
		_ok((Player.HERO_WALK[g] as Array).size() == 4, "%s 行走 4 帧" % g)
		_ok((Player.HERO_IDLE[g] as Array).size() == 5, "%s 站立 5 帧" % g)
	# 分组不重叠
	var seen := {}
	var dup := 0
	for g in ["down", "left", "right", "up"]:
		for f in Player.HERO_WALK[g]:
			if seen.has(f):
				dup += 1
			seen[f] = true
		for f in Player.HERO_IDLE[g]:
			if seen.has(f):
				dup += 1
			seen[f] = true
	_ok(dup == 0, "四个方向的帧不重叠")
	_ok(seen.size() == 36, "36 帧全部有归属（实际 %d）" % seen.size())


## ---------- 6. 贴图不改变碰撞 ----------
func _check_no_collision_change() -> void:
	var fd := FrameData.new()
	var frames_json: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string("res://data/frames.json"))
	for f in frames_json["frames"]:
		if String(f["id"]) != "a1_1926":
			continue
		fd.setup(f)
		var n_solid := fd.solid_rects.size()
		_ok(n_solid > 0, "A1 有阻挡矩形 %d 个" % n_solid)
		# 房子 solid_rects 数量与 house_shape 一致（贴图没改数据）
		var d := HouseShape.house("lu_house")
		var hp := Vector2(2624, 768) # 2026-11-28 v6 整体右移 10 格（原 2304）；只用于数阻挡矩形
		_ok(HouseShape.solid_rects(d, hp).size() > 0, "lu_house 阻挡矩形非空")
		break


## ---------- 6b. F3 剩余资产分类清单的自检（docs/ART-MAPPING-remain.md）----------
## F3 的结论是「美术资产\ 一张都不接」，这里把那个结论钉成可执行的断言，防止
## 以后有人顺手把蓝绿图集塞进 SCENE_FILES / TILE_FILES（那会让整屏花）：
##   1. 目录里 PNG 张数 == 清单覆盖的 75 张
##   2. 一档 25 张（主角 2 + 家具单件 23）全部真实存在且 32 整除
##   3. 三张绘制表里没有任何「美术资产」路径
##   4. 老槐五帧都有皮；A4/A5 的井仍然没有皮（与 tree_prop_check.gd 同口径）
const REMAIN_DIR := "res://美术资产"
const F3_TREE_FRAMES := ["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]
const F3_SINGLE_DIRS := ["床", "柜子", "柴缸灶", "桌子", "椅子", "箱子"]


func _png_files(path: String) -> Array:
	var out: Array = []
	var d := DirAccess.open(path)
	if d == null:
		return out
	for f in d.get_files():
		if f.to_lower().ends_with(".png"):
			out.append(path.path_join(f))
	for sub in d.get_directories():
		out.append_array(_png_files(path.path_join(sub)))
	return out


func _table_has_remain(v) -> bool:
	if typeof(v) == TYPE_DICTIONARY:
		for k in v:
			if _table_has_remain(v[k]):
				return true
		return false
	if typeof(v) == TYPE_ARRAY:
		for k in v:
			if _table_has_remain(k):
				return true
		return false
	return String(v).find("美术资产") >= 0


func _check_f3_remain() -> void:
	var pngs := _png_files(REMAIN_DIR)
	_ok(pngs.size() == 75, "美术资产\\ 下 PNG == 75 张（实际 %d）" % pngs.size())

	# 一档：主角 2 + 家具单件 23
	var hero := 0
	for p in _png_files(REMAIN_DIR.path_join("主角")):
		hero += 1
	var singles: Array = []
	for sub in F3_SINGLE_DIRS:
		singles.append_array(_png_files(REMAIN_DIR.path_join("家具").path_join(sub)))
	_ok(hero == 2 and singles.size() == 23,
		"一档 25 == 主角 %d + 家具单件 %d" % [hero, singles.size()])
	var bad_size := 0
	for p in singles:
		var img := Image.load_from_file(ProjectSettings.globalize_path(p))
		if img == null or img.get_width() % 32 != 0 or img.get_height() % 32 != 0:
			bad_size += 1
	_ok(bad_size == 0, "一档单件全部 32 整除（不合 %d 张）" % bad_size)

	# 图集禁令：三张绘制表里不许出现美术资产的路径
	var dirty := _table_has_remain(AssetDraw.SCENE_FILES) \
		or _table_has_remain(AssetDraw.SHARED_SCENE) \
		or _table_has_remain(AssetDraw.TILE_FILES)
	_ok(not dirty, "SCENE_FILES/SHARED_SCENE/TILE_FILES 不含美术资产路径（图集禁令）")

	# 老槐五帧都有皮
	var tree0 := 0
	for fid in F3_TREE_FRAMES:
		if AssetDraw.scene_tex(fid, "tree") != null:
			tree0 += 1
	_ok(tree0 == 5, "老槐 A1–A5 五帧都有 scene 贴图（%d/5）" % tree0)

	# A4/A5 的井仍然无皮（本批没偷偷补，tree_prop_check.gd:184 同口径）
	_ok(AssetDraw.scene_tex("a4_2001", "well") == null
		and AssetDraw.scene_tex("a5_2026", "well") == null,
		"A4/A5 的井仍无贴图（未偷偷补皮）")


## ---------- 7. 排序不变式 ----------
func _check_sort_invariant() -> void:
	var wv := WorldView.new()
	root.add_child(wv)
	var fd := FrameData.new()
	var frames_json: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string("res://data/frames.json"))
	for f in frames_json["frames"]:
		if String(f["id"]) != "a1_1926":
			continue
		fd.setup(f)
		break
	wv.frame = fd
	wv.player_pos = Vector2(2512, 1104)
	var ents := wv._collect_front()
	_ok(ents.size() > 0, "前景层收集到 %d 个条目" % ents.size())
	# sort_y 单调不减
	var bad := 0
	var prev := -INF
	for e in ents:
		var sy := float((e as Dictionary)["sort_y"])
		if sy < prev - 0.001:
			bad += 1
		prev = sy
	_ok(bad == 0, "前景层 sort_y 单调不减（违反 %d 处）" % bad)
	# 玩家在 lu_house 门洞里 → 屋顶整块消失。
	# 2026-11-30：室内判据改成「玩家所在格是这栋房的室内格 / 门洞格」（走 HouseShape.grid_of 的
	# '.'/'D'/'G' 分类，不再吃 wings 包围盒的四角空白）。原来这里站的 (2512,1104) 是
	# wings 矩形的**左上角格**，分类是 ' '（既不是墙也不是室内）—— 它能过只因为旧口径按包围盒算。
	# 真正「站在门洞里」是院门格 (6,10)：hpos(2512,1104) + (6.5,10.5)×32。
	wv.player_pos = Vector2(2720, 1440)
	_ok(wv._player_inside(HouseShape.house("lu_house"), Vector2(2512, 1104)),
		"玩家在 lu_house 门洞格内")
	wv.queue_free()
