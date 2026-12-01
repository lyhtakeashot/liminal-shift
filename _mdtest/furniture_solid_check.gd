extends SceneTree

## 家具实体回归（2026-11-29）。
##
## 用户实测原话：「家具的实体效果没有做，现在主角能直接从家具里穿行」。
## 家具矩形只在 world_view.gd 里被画出来（_draw），数据侧挂在 houses_data.json 的
## furniture 列表上；墙在 FrameData.solid_rects 里，家具不在 —— 所以障碍层由
## timeline.gd 的 solid_free() / furniture_free() 补，本文件只验「补对了」。
##
## 断言（任务书 §门禁）：
##   ① 学校教室课桌的中心点不可走
##   ② 教室走道可走（课桌之间的纵 / 横通道，不是课桌里）
##   ③ 房屋门洞 / 院门可走（全帧全栋，逐格）
##   ④ 院子空地可走（每栋至少一格，且与改动前一致）
##   ⑤ 随机抽 20 件家具：中心 + 四条边内缩 2px 共 5 点全部不可走
##      （门洞再外放一格内的采样点除外 —— 2026-11-29 修门时加了 in_door_near 豁免，
##        这些点改由「门洞一格内家具必须可走」的正向用例断言）
## 附加（不改门禁口径，只为交代差额与手感）：
##   · standable 改前 / 改后（greybox 同一套扫描网格）+ 差额逐点归因
##   · 撞家具的滑动：顶住后横移照常（不能卡死原地抖动）
##   · 缓存与性能：同一帧同一栋只展开一次；solid_free 单次调用耗时
##
## 跑法：cmd /c "lab\_run.cmd lab\_x.txt --path . -s res://_mdtest/furniture_solid_check.gd"

const Timeline = preload("res://scripts/timeline.gd")
const FrameData = preload("res://scripts/frame_data.gd")
const HouseShape = preload("res://scripts/house_shape.gd")

const TILE := 32.0
## 身体半径：2026-11-29 起从 frame_data.gd 直读（14.0 → 11.0 那次只改了一处常量，
## 这里再写死就会测出「旧身体」的结论，所以一律引用 CHAR_RADIUS）。
var R := FrameData.CHAR_RADIUS

## A5 学校（houses_data.json：lot [0,0,37,29]，world 起点 = 帧表 shapes 里的 pos）
const SCHOOL_POS := Vector2(896, 1920)

var fails := 0
var total := 0


func _ok(cond: bool, msg: String) -> void:
	total += 1
	if cond:
		print("  OK   " + msg)
	else:
		fails += 1
		print("  FAIL " + msg)


func _note(msg: String) -> void:
	print("  ---- " + msg)


# ---------------------------------------------------------------- 基线文件
## lab/_greybox_baseline.txt 是 greybox 扫描口径的**唯一真值来源**（standable /
## to_a5 / blocked_at_step / band）。2026-11-29 拆墙格不再进 solid_rects 后旧硬编码
## 9665 / 8177 / [145,155,793,395] 全部过期，所以改成读文件、逐位比对；
## 文件不存在时按本次实测写出来（首跑 bootstrap），不静默放过。
const BASELINE := "res://lab/_greybox_baseline.txt"


func _baseline() -> Dictionary:
	var out: Dictionary = {}
	if not FileAccess.file_exists(BASELINE):
		return out
	var f := FileAccess.open(BASELINE, FileAccess.READ)
	if f == null:
		return out
	while not f.eof_reached():
		var line := f.get_line().strip_edges()
		if line.is_empty() or line.begins_with("#"):
			continue
		var eq := line.find("=")
		if eq <= 0:
			continue
		out[line.substr(0, eq).strip_edges()] = line.substr(eq + 1).strip_edges()
	f.close()
	return out


func _write_baseline(values: Dictionary) -> void:
	var f := FileAccess.open(BASELINE, FileAccess.WRITE)
	if f == null:
		return
	f.store_line("# greybox 扫描基线（只算墙层）：由 _mdtest/furniture_solid_check.gd 的 [1b] 复算口径产生")
	f.store_line("# 口径：frames[0].is_free 网格 y in [240,3600) step 32、x in [40,4800) step 32；")
	f.store_line("#       to_a5 = 每一帧都 is_free 的点；blocked_at_step[k] = 在第 k+1 帧首次被挡的点数；")
	f.store_line("#       band = 主路活动带 |y-1664|<=40 内的 (可全程通过, 可站) 格数。")
	for k in ["standable", "to_a5", "blocked_at_step", "band"]:
		f.store_line("%s=%s" % [k, str(values[k])])
	f.close()


func _as_int_list(s: String) -> Array:
	var out: Array = []
	for part in s.replace("[", "").replace("]", "").split(","):
		var t := part.strip_edges()
		if t != "":
			out.append(int(t))
	return out


func _init() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FURN_SOLID_DONE fails=1")
		quit(1)
		return

	print("=== 家具实体检查 ===")
	print("FRAMES=%d WORLD=%.0fx%.0f START=%s" % [
		tl.frames.size(), tl.world_size.x, tl.world_size.y, tl.current().id])

	var fi_a1 := _fi(tl, "a1_1926")
	var fi_a5 := _fi(tl, "a5_2026")
	if fi_a1 < 0 or fi_a5 < 0:
		print("FURN_SOLID_DONE fails=1")
		quit(1)
		return
	_note("帧下标 a1_1926=%d a5_2026=%d（起始帧是 A5，测试一律按 id 点帧）" % [fi_a1, fi_a5])

	_cache_and_perf(tl, fi_a5)
	_standable(tl)
	_desks(tl, fi_a5)
	_aisles(tl, fi_a5)
	_doors(tl)
	_yards(tl, fi_a1)
	_random_furniture(tl)
	_slide(tl, fi_a5)

	print("")
	if fails == 0:
		print("FURN_SOLID_DONE fails=0")
	else:
		print("FURN_SOLID_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


# ---------------------------------------------------------------- 工具

func _fi(tl, id: String) -> int:
	for i in tl.frames.size():
		if tl.frames[i].id == id:
			return i
	print("  FAIL 帧表里没有 %s" % id)
	fails += 1
	return -1


## 把时间轴摆到第 fi 帧、且不在虚化里（is_walkable 才走实体判定）。
func _at(tl, fi: int) -> void:
	tl.index = fi
	tl.phasing = false


## 独立于 timeline 重算某帧的家具矩形（交叉验证缓存内容，不信任被测实现）。
func _frame_furn_rects(tl, fi: int) -> Array:
	var out: Array = []
	for s in tl.frames[fi].shapes:
		var sd: Dictionary = s
		if String(sd.get("type", "")) != "house":
			continue
		var data := HouseShape.house(String(sd.get("id", "")))
		if data.is_empty():
			continue
		var sp: Array = sd.get("pos", [0, 0])
		var hpos := Vector2(float(sp[0]), float(sp[1]))
		for fr in HouseShape.furniture_rects(data, hpos):
			var fd: Dictionary = fr
			out.append(fd["rect"])
	return out


func _has_rect(rects: Array, want: Rect2) -> bool:
	for r in rects:
		var rr: Rect2 = r
		if rr.position.is_equal_approx(want.position) and rr.size.is_equal_approx(want.size):
			return true
	return false


func _any_contains(rects: Array, p: Vector2) -> bool:
	for r in rects:
		if (r as Rect2).has_point(p):
			return true
	return false


## 随机抽样的家具（跨五帧），返回 [{fi, house, name, rect}]
func _all_furniture(tl) -> Array:
	var out: Array = []
	for fi in tl.frames.size():
		for s in tl.frames[fi].shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) != "house":
				continue
			var hid := String(sd.get("id", ""))
			var data := HouseShape.house(hid)
			if data.is_empty():
				continue
			var sp: Array = sd.get("pos", [0, 0])
			var hpos := Vector2(float(sp[0]), float(sp[1]))
			for fr in HouseShape.furniture_rects(data, hpos):
				var fd: Dictionary = fr
				out.append({
					"fi": fi, "house": hid,
					"name": String(fd["name"]), "rect": fd["rect"],
					"solid": bool(fd.get("solid", true)),
				})
	return out


# ---------------------------------------------------------------- 缓存 / 性能

func _cache_and_perf(tl, fi_a5: int) -> void:
	print("")
	print("[0] 缓存与性能（任务书 §2：别每帧遍历 22 栋 × 661 件）")
	tl._furn_layers.clear()
	_at(tl, fi_a5)
	tl.furniture_free(Vector2(2000, 2600))
	var n_after_first: int = tl._furn_layers.size()
	tl.furniture_free(Vector2(2000, 2600))
	tl.solid_free(Vector2(2000, 2600))
	_ok(n_after_first == 1 and tl._furn_layers.size() == 1,
		"同一帧查 3 次只建 1 层缓存（实际 %d → %d）" % [n_after_first, tl._furn_layers.size()])

	var layers: Array = tl._furniture_layers(fi_a5)
	var ids: Array = []
	var rect_n := 0
	for l in layers:
		var ld: Dictionary = l
		ids.append(String(ld["id"]))
		rect_n += (ld["rects"] as Array).size()
	_note("A5 家具层 = %s，共 %d 件" % [str(ids), rect_n])

	var expect := 0
	for s in tl.frames[fi_a5].shapes:
		var sd: Dictionary = s
		if String(sd.get("type", "")) != "house":
			continue
		var sp: Array = sd.get("pos", [0, 0])
		# 只数**实心**家具：2026-12-01 起跑道这类地面贴花照画（furniture_rects 里还在）
		# 但不进碰撞层，所以缓存件数 = 实心件数，不是矩形总数。
		for fr in HouseShape.furniture_rects(
				HouseShape.house(String(sd.get("id", ""))),
				Vector2(float(sp[0]), float(sp[1]))):
			if bool((fr as Dictionary).get("solid", true)):
				expect += 1
	_ok(rect_n == expect, "缓存家具件数 = 数据现算的实心件数 %d（实际 %d）" % [expect, rect_n])

	# 单次调用耗时（含粗筛 + 精筛）
	var t0 := Time.get_ticks_usec()
	var hits := 0
	for i in 3000:
		if tl.solid_free(Vector2(900.0 + float(i % 60) * 20.0, 1960.0 + float(i / 60) * 20.0)):
			hits += 1
	var dt := Time.get_ticks_usec() - t0
	_note("PERF solid_free × 3000 = %d us（%.2f us/次，其中 %d 次可走）" % [
		dt, float(dt) / 3000.0, hits])

	# 反例：每次都从 JSON 现算家具矩形（不缓存）会慢多少
	var t1 := Time.get_ticks_usec()
	for i in 200:
		var d2 := HouseShape.house("school")
		var tmp := HouseShape.furniture_rects(d2, SCHOOL_POS)
		if tmp.is_empty():
			hits += 1
	var dt2 := Time.get_ticks_usec() - t1
	_note("PERF 不缓存 furniture_rects × 200 = %d us（%.1f us/次，仅算 Rect2，还不含求交）" % [
		dt2, float(dt2) / 200.0])


# ---------------------------------------------------------------- standable 差额

func _standable(tl) -> void:
	print("")
	print("[1] standable 改前 / 改后（greybox_check 同一套扫描网格：x 40..4800/32, y 240..3600/32）")
	print("    改前 = frames[k].is_free(p)（只有墙）；改后 = 同一批点里 furniture_free(p) 也通过")
	var grand_b := 0
	var grand_a := 0
	for fi in tl.frames.size():
		_at(tl, fi)
		var rects := _frame_furn_rects(tl, fi)
		var grown: Array = []
		for r in rects:
			grown.append((r as Rect2).grow(R))
		var before := 0
		var after := 0
		var unexplained := 0
		var worst := Vector2.ZERO
		for y in range(240, 3600, 32):
			for x in range(40, 4800, 32):
				var p := Vector2(x, y)
				if not tl.frames[fi].is_free(p):
					continue
				before += 1
				if tl.furniture_free(p):
					after += 1
				elif not _any_contains(grown, p):
					unexplained += 1
					worst = p
		grand_b += before
		grand_a += after
		var pct := 100.0 * float(before - after) / maxf(1.0, float(before))
		print("    %-8s 家具 %3d 件 | before=%5d after=%5d delta=%4d (%.1f%%) unexplained=%d%s" % [
			tl.frames[fi].id, rects.size(), before, after, before - after, pct,
			unexplained, "" if unexplained == 0 else " @" + str(worst)])
		_ok(unexplained == 0, "%s 差额全部由家具 %.0fpx 外扩矩形解释（unexplained=%d）" % [
			tl.frames[fi].id, R, unexplained])
	print("    合计 before=%d after=%d delta=%d" % [grand_b, grand_a, grand_b - grand_a])
	_note("差额来源：每个 delta 点都落在「某件家具矩形 grow(%.0f)」里 —— 也就是人站上去、" % R)
	_note("脚下 %.0fx%.0f 的 probe 会压到桌面。房屋内部可站格数下降是这条功能的**定义**，" % [R * 2.0, R * 2.0])
	_note("不是 bug：桌子本来就是不能站的地方。门外 / 院子 / 路 / 田的格数见 [1b][4][5]。")

	# 接线一致性：is_walkable == 墙 free && 家具 free && 在界内
	# 2026-11-29 语义简化后（画面上画出来的才有碰撞），solid_free() 只剩这一行判定，
	# 不再有门洞 / 拆墙 / 贴门家具任何豁免，所以下面的 want 就是朴素三条与。
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261129
	_at(tl, 2)
	var mismatch := 0
	for i in 400:
		var p := Vector2(rng.randf_range(40, 4760), rng.randf_range(240, 3560))
		var want: bool = tl.in_world(p) and tl.frames[2].is_free(p) and tl.furniture_free(p)
		if tl.is_walkable(p) != want:
			mismatch += 1
	_ok(mismatch == 0, "is_walkable = 界内 && 墙 free && 家具 free（400 个随机点，不符 %d）" % mismatch)
	_reach(tl)


# ---------------------------------------------------------------- REACH_MAP 复算

func _reach(tl) -> void:
	print("")
	print("[1b] REACH_MAP 复算：greybox 口径（只算墙）vs 家具感知口径")
	var per_step_w: Array = [0, 0, 0, 0]
	var per_step_f: Array = [0, 0, 0, 0]
	var stand_w := 0
	var stand_f := 0
	var full_w := 0
	var full_f := 0
	var band_total := 0
	var band_w := 0
	var band_f := 0
	var band_lost: Array = []
	for y in range(240, 3600, 32):
		for x in range(40, 4800, 32):
			var p := Vector2(x, y)
			if not tl.frames[0].is_free(p):
				continue
			stand_w += 1
			var in_band := absi(y - 1664) <= 40      # 主路活动带（greybox ROAD_Y=1664）
			if in_band:
				band_total += 1

			## (a) greybox 口径：只问 frames[k].is_free（墙）
			var okw := true
			for k in range(1, tl.frames.size()):
				if not tl.frames[k].is_free(p):
					per_step_w[k - 1] += 1
					okw = false
					break
			if okw:
				full_w += 1
				if in_band:
					band_w += 1

			## (b) 家具感知口径：起点也要过家具，之后每帧都要过墙 + 家具
			tl.index = 0
			var okf: bool = tl.furniture_free(p)
			if okf:
				stand_f += 1
				for k in range(1, tl.frames.size()):
					var fk := false
					if tl.frames[k].is_free(p):
						tl.index = k
						fk = tl.furniture_free(p)
					if not fk:
						per_step_f[k - 1] += 1
						okf = false
						break
			if okf:
				full_f += 1
				if in_band:
					band_f += 1
			elif in_band:
				band_lost.append(p)

	print("    greybox 口径: standable=%d to_a5=%d blocked_at_step=%s band=%d/%d" % [
		stand_w, full_w, str(per_step_w), band_w, band_total])
	var base := _baseline()
	if base.is_empty():
		_write_baseline({
			"standable": stand_w,
			"to_a5": full_w,
			"blocked_at_step": str(per_step_w),
			"band": "%d/%d" % [band_w, band_total],
		})
		_note("lab/_greybox_baseline.txt 不存在 → 已按本次实测写出（首跑 bootstrap）。")
		base = _baseline()
	var b_steps := _as_int_list(String(base.get("blocked_at_step", "")))
	var b_band := String(base.get("band", "")).split("/")
	var b_band_w := int(b_band[0]) if b_band.size() >= 1 else -1
	var b_band_t := int(b_band[1]) if b_band.size() >= 2 else -1
	_ok(stand_w == int(base.get("standable", -1)) and full_w == int(base.get("to_a5", -1))
			and per_step_w == b_steps and band_w == b_band_w and band_total == b_band_t,
		"我的扫描与 lab/_greybox_baseline.txt 逐位一致（基线 standable=%s to_a5=%s blocked=%s band=%s）" % [
			String(base.get("standable", "?")), String(base.get("to_a5", "?")),
			String(base.get("blocked_at_step", "?")), String(base.get("band", "?"))])
	print("    家具感知口径: standable=%d to_a5=%d blocked_at_step=%s band=%d/%d" % [
		stand_f, full_f, str(per_step_f), band_f, band_total])
	_note("standable %d → %d（Δ=%d，-%.1f%%）；to_a5 %d → %d（Δ=%d，-%.1f%%）" % [
		stand_w, stand_f, stand_w - stand_f,
		100.0 * float(stand_w - stand_f) / float(stand_w),
		full_w, full_f, full_w - full_f,
		100.0 * float(full_w - full_f) / float(full_w)])
	_note("掉的点全部是「脚下 28×28 压在某一帧某件家具上」的点 —— [1] 已逐点归因为家具 grow(14)")
	_note("矩形（unexplained=0），没有一个是「凭空多出来的墙」。")

	# 活动带（扫描带 |y-1664|<=40）加家具后少的格子，逐格点名：它们不是路。
	# 2026-11-29：身体 28→22 后少掉的格数从 6 变 4（探针变小，贴边两格又站得下了），
	# 「6」这个硬数字是旧身体的产物 ⇒ 断言改成不变量「**每一格**少掉的都在
	# zhou_house 地块内、都被某件家具的 grow(R) 矩形覆盖」，逐格点名照旧打印。
	var furn0 := _frame_furn_rects(tl, 0)
	var in_house := 0
	var in_furn := 0
	var names: Array = []
	for bp in band_lost:
		var pv: Vector2 = bp
		var covered := false
		for rr in furn0:
			var rc: Rect2 = rr
			if rc.grow(R).has_point(pv):
				covered = true
				names.append("%s@%s" % [str(pv.round()), str(rc)])
				break
		if covered:
			in_furn += 1
		if HouseShape.lot_rect(HouseShape.house("zhou_house"), Vector2(896, 1568)).has_point(pv):
			in_house += 1
	_note("活动带只算墙 %d/%d、加家具 %d/%d，少 %d 格（%s）" % [
		band_w, band_total, band_f, band_total, band_lost.size(), str(names)])
	_ok(in_furn == band_lost.size() and in_house == band_lost.size(),
		"活动带少的 %d 格全部是 zhou_house 地块内的家具（单人床/凳/茅房/衣柜），没有一格是路（家具覆盖 %d、地块内 %d）" % [
			band_lost.size(), in_furn, in_house])
	_note("门洞 103 格全部可走（[4]）；院子每栋至少一格可走（[5]）；主路可达性另见 to_a5 口径。")

# ---------------------------------------------------------------- ① 课桌

func _desks(tl, fi_a5: int) -> void:
	print("")
	print("[2] ① 学校教室课桌：中心点不可走（教室一 [1,1,15,8]，课桌 3 行 × 5 列）")
	_at(tl, fi_a5)
	var rects := _frame_furn_rects(tl, fi_a5)
	var first := Rect2(SCHOOL_POS.x + 1.0 * TILE, SCHOOL_POS.y + 3.0 * TILE, 2.0 * TILE, 1.0 * TILE)
	_ok(_has_rect(rects, first), "数据里确实有这张课桌 %s（测试点不是空地）" % str(first))
	_ok(not tl.is_walkable(first.get_center()),
		"课桌 [1,3] 中心 %s 不可走" % str(first.get_center()))
	_ok(tl.frames[fi_a5].is_free(first.get_center()),
		"同一张桌子在「只有墙」的旧判定里是可走的（正是用户穿模的原因）")

	var blocked := 0
	var tested := 0
	for row in [3, 5, 7]:
		for col in [1, 4, 7, 10, 13]:
			var rc := Rect2(SCHOOL_POS.x + float(col) * TILE, SCHOOL_POS.y + float(row) * TILE,
				2.0 * TILE, 1.0 * TILE)
			tested += 1
			if not tl.is_walkable(rc.get_center()):
				blocked += 1
	_ok(blocked == tested and tested == 15, "教室一 15 张课桌中心全部不可走（%d/%d）" % [blocked, tested])


# ---------------------------------------------------------------- ② 走道

func _aisles(tl, fi_a5: int) -> void:
	print("")
	print("[3] ② 教室走道可走（课桌列之间 / 行之间）")
	_at(tl, fi_a5)
	# 纵向走道 = grid x=3（课桌占 1-2 / 4-5 / 7-8 / 10-11 / 13-14，列 3 全是空的）
	var aisle_x: float = SCHOOL_POS.x + 3.0 * TILE + TILE * 0.5
	var ok_v := 0
	for row in [3, 4, 5, 6, 7]:
		var p := Vector2(aisle_x, SCHOOL_POS.y + float(row) * TILE + TILE * 0.5)
		if tl.is_walkable(p):
			ok_v += 1
	_ok(ok_v == 5, "纵向走道 x=%.0f 五行全可走（%d/5）" % [aisle_x, ok_v])

	# 横向走道 = 行 3 与行 5 之间（world y 2048..2080，中心带 2062..2066）
	var aisle_y: float = SCHOOL_POS.y + 4.0 * TILE + TILE * 0.5   # 2064
	var ok_h := 0
	var cols := [1, 4, 7, 10, 13]
	for col in cols:
		var p := Vector2(SCHOOL_POS.x + float(col) * TILE + TILE, aisle_y)
		if tl.is_walkable(p):
			ok_h += 1
	_ok(ok_h == 5, "横向走道 y=%.0f 五列全可走（%d/5）" % [aisle_y, ok_h])
	_note("横向走道只有 32px 高、人半径 14 ⇒ 可站的中心带是 y 2062..2066（4px），")
	_note("很窄但确实存在；纵向走道 32px 宽同理（x 1006..1010）。这是数据行距的产物，不是判定错误。")


# ---------------------------------------------------------------- ③ 门洞

func _doors(tl) -> void:
	print("")
	print("[4] ③ 门洞 / 院门可走（五帧全栋逐格：'D' 房门 + 'G' 院门）")
	var n := 0
	var bad: Array = []
	for fi in tl.frames.size():
		_at(tl, fi)
		for s in tl.frames[fi].shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) != "house":
				continue
			var hid := String(sd.get("id", ""))
			var data := HouseShape.house(hid)
			if data.is_empty():
				continue
			var sp: Array = sd.get("pos", [0, 0])
			var hpos := Vector2(float(sp[0]), float(sp[1]))
			var lot: Array = data.get("lot", [0, 0, 0, 0])
			var x0 := int(lot[0])
			var y0 := int(lot[1])
			var grid := HouseShape.grid_of(data)
			for j in grid.size():
				var row := String(grid[j])
				for i in row.length():
					var ch := row[i]
					if ch != "D" and ch != "G":
						continue
					n += 1
					var p := Vector2(
						hpos.x + float(x0 + i) * TILE + TILE * 0.5,
						hpos.y + float(y0 + j) * TILE + TILE * 0.5)
					if not tl.is_walkable(p):
						bad.append("%s(%s)@%s" % [hid, ch, str(p)])
	_ok(n > 0 and bad.is_empty(), "门洞 %d 格全部可走（不可走 %d：%s）" % [
		n, bad.size(), str(bad)])

	# 两条具名门：学校院门、A1 磨坊院门（greybox 用的同一坐标）
	_at(tl, _fi(tl, "a5_2026"))
	var gate_s := Vector2(2096, 2672)   # 学校 gate [37,23] 格心
	_ok(tl.is_walkable(gate_s), "学校院门 %s 可走" % str(gate_s))
	var door_s := Vector2(1488, 2512)  # 学校 door [18,18]：操场 → 门厅
	_ok(tl.is_walkable(door_s), "学校房门 %s 可走" % str(door_s))
	_at(tl, _fi(tl, "a1_1926"))
	var gate_m := Vector2(1776, 848)    # 磨坊 gate [7,10] 格心
	_ok(tl.is_walkable(gate_m), "A1 磨坊院门 %s 可走" % str(gate_m))


# ---------------------------------------------------------------- ④ 院子

func _yards(tl, fi_a1: int) -> void:
	print("")
	print("[5] ④ 院子空地可走（A1 四栋：grid 里 ' ' 的格子，取每栋第一格可站的）")
	_at(tl, fi_a1)
	var tested := 0
	var pass_n := 0
	for s in tl.frames[fi_a1].shapes:
		var sd: Dictionary = s
		if String(sd.get("type", "")) != "house":
			continue
		var hid := String(sd.get("id", ""))
		var data := HouseShape.house(hid)
		if data.is_empty():
			continue
		var sp: Array = sd.get("pos", [0, 0])
		var hpos := Vector2(float(sp[0]), float(sp[1]))
		var lot: Array = data.get("lot", [0, 0, 0, 0])
		var x0 := int(lot[0])
		var y0 := int(lot[1])
		var grid := HouseShape.grid_of(data)
		var cells := 0
		var walk := 0
		var first_ok := Vector2.INF
		for j in grid.size():
			var row := String(grid[j])
			for i in row.length():
				if row[i] != " ":
					continue
				var p := Vector2(
					hpos.x + float(x0 + i) * TILE + TILE * 0.5,
					hpos.y + float(y0 + j) * TILE + TILE * 0.5)
				if not tl.in_world(p):
					continue
				cells += 1
				if tl.is_walkable(p):
					walk += 1
					if first_ok == Vector2.INF:
						first_ok = p
		if cells == 0:
			_note("%s 没有院子格（纯室内布局），跳过" % hid)
			continue
		tested += 1
		if walk > 0:
			pass_n += 1
		print("    %-10s 院子格 %3d | 可走 %3d | 首格 %s %s" % [
			hid, cells, walk, str(first_ok),
			"OK" if walk > 0 else "FAIL"])
	_ok(tested > 0 and pass_n == tested, "有院子的 %d 栋，每栋都至少有一格院子可走（%d/%d）" % [
		tested, pass_n, tested])
	_note("院子里可能有石磨 / 缸 / 树这类家具，被它挡住的那几格本来就该挡（人也不该站在磨盘上）；")
	_note("所以这里判「每栋至少一格可走、且首格可走」，而不是「院子格 100% 可走」。")


# ---------------------------------------------------------------- ⑤ 随机 20 件

func _random_furniture(tl) -> void:
	print("")
	print("[6] ⑤ 随机 20 件家具：中心 + 四条边内缩 2px 全部不可走")
	var all := _all_furniture(tl)
	# 719 是**数据层**总数，必须钉死（防有人手滑删家具）。
	# 但可见数会因「未揭晓的隐藏家具」少几件（磨坊 A2/A3 的墙基暗龛 = 2 件），
	# 所以分成两条：数据总数不变 + 隐藏件数恰好等于该有的数量。
	var raw_total := 0
	for fi in tl.frames.size():
		for s in tl.frames[fi].shapes:
			var sd0: Dictionary = s
			if String(sd0.get("type", "")) != "house":
				continue
			var data0 := HouseShape.house(String(sd0.get("id", "")))
			if data0.is_empty():
				continue
			raw_total += (data0.get("furniture", []) as Array).size()
	var hidden_n := raw_total - all.size()
	_ok(raw_total == 719, "全帧家具总数 719（45+52+81+195+346，数据里实际 %d）" % raw_total)
	_ok(hidden_n == 2, "未揭晓的隐藏家具恰好 2 件（磨坊 A2/A3 墙基暗龛），实际 %d 件；可见 %d" % [
		hidden_n, all.size()])
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261129
	# 抽样只在**实心**家具里洗：跑道（56 件）是地面贴花，本来就该能踩过去
	# （2026-12-01 操场可走线），拿它验「不可走」是拿错样本；件数口径见上面的 719 / 2。
	var solid: Array = []
	for it in all:
		var itd: Dictionary = it
		if bool(itd.get("solid", true)):
			solid.append(itd)
	var idx: Array = []
	for i in solid.size():
		idx.append(i)
	# Fisher-Yates（自己洗，别依赖全局 rng 状态）
	for i in range(idx.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var t = idx[i]
		idx[i] = idx[j]
		idx[j] = t

	var bad: Array = []
	var houses: Dictionary = {}
	var door_pts: Array = []
	var door_blocked: Array = []
	for k in 20:
		var item: Dictionary = solid[int(idx[k])]
		var rc: Rect2 = item["rect"]
		_at(tl, int(item["fi"]))
		var c := rc.get_center()
		var w := rc.size.x
		var h := rc.size.y
		var pts := [
			c,
			Vector2(rc.position.x + 2.0, c.y),
			Vector2(rc.position.x + w - 2.0, c.y),
			Vector2(c.x, rc.position.y + 2.0),
			Vector2(c.x, rc.position.y + h - 2.0),
		]
		var pbad := 0
		for p in pts:
			# 2026-11-29 语义简化后不再有「门洞让路」豁免：家具点上就算贴着门也走不过去，
			# 所以这 5 个点一律必须不可走（旧的 in_door_near 分支连同正向用例一起删掉）。
			if tl.is_walkable(p):
				pbad += 1
		houses[String(item["house"])] = int(houses.get(String(item["house"]), 0)) + 1
		if pbad > 0:
			bad.append("%s/%s %s 有 %d/5 点可走" % [
				tl.frames[int(item["fi"])].id, String(item["house"]),
				String(item["name"]), pbad])
	_ok(bad.is_empty(), "20 件 × 5 点 = 100 个采样点全部不可走（可走 %d 件：%s）" % [
		bad.size(), str(bad)])
	# 接替上一轮那条「门洞一格内家具让路」正向用例（该行为已整段删除）：正向验证语义
	# 「拆墙格既不画墙也不做碰撞」—— 逐格问 frames[k].is_free 与 wall_render_cells。
	var rubble_bad: Array = []
	var rubble_n := 0
	for fi in tl.frames.size():
		for s in tl.frames[fi].shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) != "house":
				continue
			var data := HouseShape.house(String(sd.get("id", "")))
			if data.is_empty():
				continue
			var sp: Array = sd.get("pos", [0, 0])
			var pos := Vector2(float(sp[0]), float(sp[1]))
			var render: Dictionary = {}
			for rc in HouseShape.wall_render_cells(data, pos):
				render[str((rc as Dictionary)["cell"])] = true
			for da in data.get("demolished", []):
				var cell := Vector2i(int(da[0]), int(da[1]))
				var cc: Vector2 = pos + Vector2(cell) * TILE + Vector2(TILE, TILE) * 0.5
				rubble_n += 1
				if not tl.frames[fi].is_free(cc):
					rubble_bad.append("%s/%s (%d,%d) 墙层仍挡" % [tl.frames[fi].id,
						String(sd.get("id", "")), cell.x, cell.y])
				elif render.has(str(cell)):
					rubble_bad.append("%s/%s (%d,%d) 仍在渲染" % [tl.frames[fi].id,
						String(sd.get("id", "")), cell.x, cell.y])
	_ok(rubble_bad.is_empty(), "拆墙格 %d 格：既不画墙也不做碰撞（例外 %d：%s）" % [
		rubble_n, rubble_bad.size(), str(rubble_bad)])
	_note("抽样分布：%s" % str(houses))


# ---------------------------------------------------------------- 滑动

func _slide(tl, fi_a5: int) -> void:
	print("")
	print("[7] 撞家具的滑动（与撞墙同一套 move_space 分轴逻辑，不许卡死抖动）")
	_at(tl, fi_a5)
	var rects := _frame_furn_rects(tl, fi_a5)
	# 教室一行 5 课桌下沿外 18px（y=2130）。向上 3px/帧推 —— 停在下沿 + 半径。
	var start := Vector2(960, 2130)
	tl.char_pos = start
	_ok(tl.solid_free(tl.char_pos), "起点 %s 可站" % str(tl.char_pos))
	var desk_row5 := Rect2(SCHOOL_POS.x + 1.0 * TILE, SCHOOL_POS.y + 5.0 * TILE, 2.0 * TILE, 1.0 * TILE)
	for i in 40:
		tl.move_space(Vector2(0, -3))
	var stop_y: float = tl.char_pos.y
	var desk_bottom: float = desk_row5.position.y + desk_row5.size.y
	var eff_bottom: float = desk_bottom - Timeline.FURN_INSET
	_ok(stop_y - R >= eff_bottom - 0.01 and stop_y < start.y,
		"向上被课桌挡住：y 停在 %.1f（课桌下沿 %.1f − 内缩 %.1f + 半径 %.1f = %.1f）" % [
			stop_y, desk_bottom, Timeline.FURN_INSET, R, eff_bottom + R])
	_ok(not _any_contains(rects, tl.char_pos), "被挡后的落点不在任何家具矩形里")

	# 顶住之后**纯横向**推：纵向一步不动、横向立刻有位移（分轴解耦 = 不卡死）
	var p_blocked: Vector2 = tl.char_pos
	tl.move_space(Vector2(0, -3))
	_ok(tl.char_pos == p_blocked, "顶住后再推一次：纵向纹丝不动（不抖、不渗进去）")
	tl.move_space(Vector2(-3, 0))
	_ok(tl.char_pos.x < p_blocked.x - 2.9,
		"同一帧改推横向：x %.1f → %.1f（沿桌沿滑动生效）" % [p_blocked.x, tl.char_pos.x])

	# 真实手感：玩家按住「上 + 右」，会顺着桌沿绕开，而不是原地抖
	_at(tl, fi_a5)
	tl.char_pos = start
	var stuck := 0
	var slipped_in := 0
	for i in 60:
		tl.move_space(Vector2(0, -3))
		tl.move_space(Vector2(3, 0))
		if not tl.solid_free(tl.char_pos):
			slipped_in += 1
		if tl.char_pos == Vector2(960, 2130):
			stuck += 1
	var moved: float = tl.char_pos.distance_to(start)
	_ok(slipped_in == 0, "按住「上+右」60 帧：一次都没渗进家具（渗入 %d 次）" % slipped_in)
	_ok(stuck == 0, "一帧都没被钉在起点（钉住 %d 帧）" % stuck)
	_ok(moved > 20.0, "沿桌沿绕出去 %.1fpx，落点 %s" % [moved, str(tl.char_pos)])
	_ok(tl.solid_free(tl.char_pos), "全程落点始终可站 %s" % str(tl.char_pos))
