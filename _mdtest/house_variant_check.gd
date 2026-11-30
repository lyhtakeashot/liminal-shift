extends SceneTree

## 磨坊 a3 两态门禁 V1–V8（`docs/PROMPT-house-variants-exec.md` §2）。
##
## 被测行为（`scripts/house_shape.gd`）：`house(id)` 按证据状态返回**变体 dict** ——
##   `open_when` 的证据还没收集 ⇒ 副本多一个 "sealed" 键（那几格是墙）；
##   已经收集         ⇒ 副本里没有 "sealed"，就是数据本来的样子（龛在地面上）。
## 渲染 / 碰撞 / 检视 / 家具全都读 `house()`，所以「画成墙、挡住人、看不出有洞」同源。
##
## 跑法（本机唯一可用姿势）：
##   cmd /c '"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path . -s res://_mdtest/house_variant_check.gd > lab\_out_variant.txt 2>&1'
##
## ⚠️ EvidenceStore 是 static：本脚本开头 clear()、结尾 clear()，**从不 save()** ⇒
##    不会造出 res://.evidence_archive.json，也不影响 greybox 的 standable 基线。
## ⚠️ 凳在数据里是 clue=false（两态都一样、本任务不改数据）⇒ V4/V5 的「可检视」
##    对凳只能验「在场（furniture_rects）」；账桌 / 暗龛是 clue=true，验 hotspots。

const HouseShape = preload("res://scripts/house_shape.gd")
const EvidenceStore = preload("res://scripts/evidence_store.gd")
const FrameData = preload("res://scripts/frame_data.gd")

const MILL := "mill_a3"
const LEDGER := "账桌"
const NICHE := "暗龛"
## ⚠️ hotspots 的 title 取的是 furniture 的 **name**（"墙基暗龛"），
##    而 furniture_rects 的 name 取的是 **short**（"暗龛"）—— 两个字段不一样，别混用。
const NICHE_NAME := "墙基暗龛"
const STOOL := "凳"
## 任务书指定的四格（绝对格坐标）。数据里必须一字不差。
const WANT := [[1, 1], [1, 2], [1, 3], [1, 4]]
## 房基落点：故意取「非 0、非整数格」的偏置 ⇒ pos 没加回去的 bug 会在这里红。
const POS := Vector2(1024.0, -64.0)
const YEAR := 1976
const STRUCT_KEYS := ["wings", "lot", "rooms", "partitions", "doors", "gate", "furniture"]

var fails := 0
var total := 0


func _ok(cond: bool, label: String) -> void:
	total += 1
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _note(msg: String) -> void:
	print("      ---- " + msg)


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	print("=== 磨坊 a3 两态门禁 V1–V8 ===")
	EvidenceStore.clear()
	var key := EvidenceStore.furniture_key(MILL, LEDGER)
	print("KEY furniture_key(%s, %s) = %s" % [MILL, LEDGER, key])
	print("POS = %s（房基落点，故意非整格对齐）" % str(POS))

	var seal_path := EvidenceStore.SAVE_PATH
	var fallback_path := "res://.evidence_archive.json"
	var had_save := FileAccess.file_exists(seal_path)
	var had_fallback := FileAccess.file_exists(fallback_path)

	# ---- V0：数据侧写对了没有 ----
	var raw: Dictionary = HouseShape.load_all().get(MILL, {})
	_ok(not raw.is_empty(), "V0a houses_data.json 里有 %s" % MILL)
	_ok(String(raw.get("open_when", "")) == key,
		"V0b open_when = %s（必须等于归一键）" % String(raw.get("open_when", "")))
	_ok(_cells_of(raw.get("sealed_walls", [])) == _want_cells(),
		"V0c sealed_walls = %s" % str(WANT))
	_ok(not EvidenceStore.is_collected(key), "V0d 起跑时账桌未入档 ⇒ 合拢态")

	# ---- 合拢态 ----
	var closed := HouseShape.house(MILL)
	_ok(closed.has("sealed") and _cells_of(closed["sealed"]) == _want_cells(),
		"V0e 合拢态 house() 带 sealed（%d 格）" % _cells_of(closed["sealed"]).size())
	var wc := _render_keys(HouseShape.wall_render_cells(closed, POS))
	var sc := _solid_keys(HouseShape.solid_rects(closed, POS), POS)
	var miss_w: Array = []
	var miss_s: Array = []
	for c in WANT:
		var k := "%d,%d" % [int(c[0]), int(c[1])]
		if not wc.has(k):
			miss_w.append(k)
		if not sc.has(k):
			miss_s.append(k)
	_ok(miss_w.is_empty(), "V1a 合拢态四格都在 wall_render_cells（缺 %s）" % str(miss_w))
	_ok(miss_s.is_empty(), "V1b 合拢态四格都在 solid_rects（缺 %s）" % str(miss_s))
	_ok(wc == sc, "V1c 合拢态 wall_render_cells 与 solid_rects **逐格相等**（%d 格，D1）" % wc.size())
	var all_full := true
	for c in HouseShape.wall_render_cells(closed, POS):
		var cd: Dictionary = c
		if not _is_want(cd["cell"]):
			continue
		if not is_equal_approx(float(cd["height"]), HouseShape.WALL_FULL):
			all_full = false
	_ok(all_full, "V1d 封墙格的高度 = WALL_FULL(%.0f)，不是「只看得到墙顶」的半高" % HouseShape.WALL_FULL)

	var fc := _furn_sig(HouseShape.furniture_rects(closed, POS))
	var hc := HouseShape.hotspots(closed, POS, YEAR)
	_ok(_has_hotspot(hc, LEDGER), "V4a 合拢态账桌可检视（hotspots）")
	_ok(_has_furn(fc, STOOL), "V4b 合拢态凳在场（furniture_rects；数据 clue=false，两态一样不可点）")
	_ok(not _has_hotspot(hc, NICHE_NAME), "V4c 合拢态暗龛不可检视（hotspots 里没有「%s」）" % NICHE_NAME)
	_ok(not _has_furn(fc, NICHE), "V4d 合拢态暗龛不在 furniture_rects（不画、不挡路）")

	# ---- V7a 合拢态：四格中心站不进去 ----
	var fd_closed = _probe_frame()
	var standable: Array = []
	for c in WANT:
		if fd_closed.is_free(_center(c)):
			standable.append("%d,%d" % [int(c[0]), int(c[1])])
	_ok(standable.is_empty(), "V7a 合拢态四格中心 is_free == false（能站的：%s）" % str(standable))

	# ---- V8 前置快照：其余 21 栋 ----
	var snap := _snapshot_all(MILL)

	# ---- V6：检视账桌 → 同一进程内立刻翻态 ----
	var res := EvidenceStore.try_collect(key, LEDGER, "粮站 · %d" % YEAR, "门禁用：账桌", YEAR)
	_ok(res != EvidenceStore.RESULT_DUPLICATE, "V6a 收集账桌返回新卡/新观察（res=%d）" % res)
	_ok(EvidenceStore.is_collected(key), "V6b 账桌已入档")
	var open := HouseShape.house(MILL)
	_ok(not open.has("sealed"), "V6c 不跳帧、不重进：house() 立刻变敞开态（sealed 键消失）")
	_ok(_cells_of(open.get("sealed", [])).is_empty(), "V6d 敞开态 sealed 为空")
	for k in STRUCT_KEYS:
		_ok(str(closed.get(k)) == str(open.get(k)),
			"V6e 两态 %s 完全相同（同一份对象，差异只有那 4 格）" % k)

	# ---- 敞开态 ----
	var wo := _render_keys(HouseShape.wall_render_cells(open, POS))
	var so := _solid_keys(HouseShape.solid_rects(open, POS), POS)
	var still_w: Array = []
	var still_s: Array = []
	for c in WANT:
		var k2 := "%d,%d" % [int(c[0]), int(c[1])]
		if wo.has(k2):
			still_w.append(k2)
		if so.has(k2):
			still_s.append(k2)
	_ok(still_w.is_empty(), "V2a 敞开态四格不在 wall_render_cells（还在的：%s）" % str(still_w))
	_ok(still_s.is_empty(), "V2b 敞开态四格不在 solid_rects（还在的：%s）" % str(still_s))
	_ok(wo == so, "V2c 敞开态 wall_render_cells 与 solid_rects **逐格相等**（%d 格，D1）" % wo.size())
	_note("合拢态墙 %d 格 → 敞开态墙 %d 格（差 %d）" % [wc.size(), wo.size(), wc.size() - wo.size()])

	var fo := _furn_sig(HouseShape.furniture_rects(open, POS))
	var ho := HouseShape.hotspots(open, POS, YEAR)
	_ok(_has_hotspot(ho, LEDGER), "V5a 敞开态账桌可检视（hotspots）")
	_ok(_has_furn(fo, STOOL), "V5b 敞开态凳在场（furniture_rects）")
	_ok(_has_hotspot(ho, NICHE_NAME), "V5c 敞开态暗龛可检视（hotspots 里出现「%s」）" % NICHE_NAME)
	_ok(_has_furn(fo, NICHE), "V5d 敞开态暗龛出现在 furniture_rects")

	# ---- V3：两态 furniture_rects 除暗龛外逐条相同 ----
	var f_only_c: Array = []
	var f_only_o: Array = []
	for s in fc:
		if not fo.has(s):
			f_only_c.append(s)
	for s in fo:
		if not fc.has(s):
			f_only_o.append(s)
	_ok(f_only_c.is_empty(), "V3a 只出现在合拢态的家具条目：%s" % str(f_only_c))
	_ok(f_only_o.size() == 1 and String(f_only_o[0]).begins_with(NICHE + "|"),
		"V3b 只出现在敞开态的家具条目只有暗龛：%s" % str(f_only_o))

	# ---- V7b/V7c：敞开态四格是地面，但仍走不进去 ----
	var fd_open = _probe_frame()
	var walkable: Array = []
	for c in WANT:
		if not fd_open.is_free(_center(c)):
			walkable.append("%d,%d" % [int(c[0]), int(c[1])])
	_ok(walkable.is_empty(), "V7b 敞开态四格中心 is_free == true（卡住的：%s）" % str(walkable))
	var lot: Array = raw.get("lot", [0, 0, 0, 0])
	var start := _yard_start(fd_open, lot)
	var seen := _reach(fd_open, start, [int(lot[0]) - 1, int(lot[1]) - 1, int(lot[2]) + 1, int(lot[3]) + 1])
	var got_desk := seen.has(Vector2i(3, 2))
	var leaked: Array = []
	for c in WANT:
		if seen.has(Vector2i(int(c[0]), int(c[1]))):
			leaked.append("%d,%d" % [int(c[0]), int(c[1])])
	_ok(got_desk, "V7c 可达性自检：从院子走得到账桌前 (3,2)（起点 %s，走过 %d 格）" % [
		str(start), seen.size()])
	_ok(leaked.is_empty(), "V7d 敞开态四格仍不可达（被墙包着；走进去的：%s）" % str(leaked))

	# ---- V8：其余 21 栋与收集前逐格相同 ----
	var after := _snapshot_all(MILL)
	var drift: Array = []
	var gated: Array = []
	for hid in snap.keys():
		var b: Dictionary = snap[hid]
		var a: Dictionary = after[hid]
		if str(a.get("walls")) != str(b.get("walls")):
			drift.append("%s.wall_render_cells" % hid)
		if str(a.get("solids")) != str(b.get("solids")):
			drift.append("%s.solid_rects" % hid)
		if str(a.get("furn")) != str(b.get("furn")):
			if bool(b.get("gated", false)):
				gated.append(String(hid))
			else:
				drift.append("%s.furniture_rects" % hid)
	_ok(drift.is_empty(), "V8a 其余 %d 栋：%s" % [snap.size(), "逐格相同" if drift.is_empty() else str(drift)])
	if not gated.is_empty():
		_note("%s 的家具列表在收集账桌后多出自己那件暗龛 —— 这是 niche_hidden_check N1–N5 的"
			% str(gated) + "既有规格（hidden_until 按同族证据键过滤），不是本任务引入的差异")

	# ---- 收尾：还原内存态，不留存档 ----
	EvidenceStore.clear()
	_ok(EvidenceStore.count() == 0, "V9a EvidenceStore 已清空（本脚本从不 save）")
	_ok(FileAccess.file_exists(seal_path) == had_save,
		"V9b %s 存在性与开跑时一致（%s）" % [seal_path, str(had_save)])
	_ok(FileAccess.file_exists(fallback_path) == had_fallback,
		"V9c %s 存在性与开跑时一致（%s）" % [fallback_path, str(had_fallback)])

	print("")
	print("HOUSE_VARIANT_DONE fails=%d checks=%d" % [fails, total])
	quit(1 if fails > 0 else 0)


# ---------------------------------------------------------------- 快照 / 工具

## 全库快照（跳过 skip_id）：{id: {walls, solids, furn, gated}}。
## walls/solids 是排序后的格键串；furn 是 "名|x, y, w, h" 排序串。
func _snapshot_all(skip_id: String) -> Dictionary:
	var out := {}
	for hid in HouseShape.load_all().keys():
		var id := String(hid)
		if id == skip_id:
			continue
		var d := HouseShape.house(id)
		out[id] = {
			"walls": _render_keys(HouseShape.wall_render_cells(d, POS)),
			"solids": _solid_keys(HouseShape.solid_rects(d, POS), POS),
			"furn": _furn_sig(HouseShape.furniture_rects(d, POS)),
			"gated": _has_hidden_until(d),
		}
	return out


func _has_hidden_until(d: Dictionary) -> bool:
	for f in d.get("furniture", []):
		if (f as Dictionary).has("hidden_until"):
			return true
	return false


## wall_render_cells → 排序后的 "x,y" 键。
func _render_keys(cells: Array) -> Array:
	var out: Array = []
	for c in cells:
		var cd: Dictionary = c
		var v: Vector2i = cd["cell"]
		out.append("%d,%d" % [v.x, v.y])
	out.sort()
	return out


## solid_rects → 反算格坐标后排序的 "x,y" 键（pos 必须加回去）。
func _solid_keys(rects: Array, pos: Vector2) -> Array:
	var out: Array = []
	for r in rects:
		var rr: Rect2 = r
		var v := Vector2i(
			int(round((rr.position.x - pos.x) / HouseShape.TILE)),
			int(round((rr.position.y - pos.y) / HouseShape.TILE)))
		out.append("%d,%d" % [v.x, v.y])
	out.sort()
	return out


## furniture_rects → "短名|x, y, w, h" 排序串（按 name+rect 比对，V3 用）。
func _furn_sig(rects: Array) -> Array:
	var out: Array = []
	for f in rects:
		var fd: Dictionary = f
		var r: Rect2 = fd["rect"]
		out.append("%s|%.0f, %.0f, %.0f, %.0f" % [
			String(fd["name"]), r.position.x, r.position.y, r.size.x, r.size.y])
	out.sort()
	return out


func _has_furn(sig: Array, nm: String) -> bool:
	for s in sig:
		if String(s).begins_with(nm + "|"):
			return true
	return false


func _has_hotspot(hs: Array, nm: String) -> bool:
	for h in hs:
		var hd: Dictionary = h
		var t := String(hd.get("title", ""))
		if t == nm or t.begins_with(nm + " · "):
			return true
	return false


## 数据里的 [x,y] 数组 → [[x,y],...]，与 WANT 同形（直接比 Array）。
func _cells_of(arr: Variant) -> Array:
	var out: Array = []
	for c in (arr as Array):
		var ca: Array = c
		out.append([int(ca[0]), int(ca[1])])
	return out


func _want_cells() -> Array:
	return _cells_of(WANT)


func _is_want(cell: Vector2i) -> bool:
	for c in WANT:
		if int(c[0]) == cell.x and int(c[1]) == cell.y:
			return true
	return false


## 格子中心的世界坐标（房基落点 POS + 半格）。
func _center(c: Variant) -> Vector2:
	var ca: Array = c
	return POS + Vector2((float(int(ca[0])) + 0.5) * HouseShape.TILE,
		(float(int(ca[1])) + 0.5) * HouseShape.TILE)


## 只含这一栋房子的临时帧：走的是真实 FrameData.setup → solid_rects → is_free 那条链。
func _probe_frame():
	var fd = FrameData.new()
	fd.setup({
		"id": "variant_probe", "year": YEAR, "ground": "#000000",
		"shapes": [{"type": "house", "id": MILL, "pos": [POS.x, POS.y], "solid": true}],
	})
	return fd


## 院子里的一个可站格（lot 倒数第二行起往上找）。
func _yard_start(fd, lot: Array) -> Vector2i:
	for y in range(int(lot[3]) - 1, int(lot[1]), -1):
		for x in range(int(lot[0]), int(lot[2]) + 1):
			var c := Vector2i(x, y)
			if fd.is_free(_center([x, y])):
				return c
	return Vector2i(int(lot[0]), int(lot[3]))


## 4 邻域 BFS（格粒度，可站 = is_free(格心)）。返回可达格集合。
func _reach(fd, start: Vector2i, bounds: Array) -> Dictionary:
	var seen := {}
	seen[start] = true
	var q: Array = [start]
	while not q.is_empty():
		var c: Vector2i = q.pop_front()
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = c + d
			if n.x < int(bounds[0]) or n.x > int(bounds[2]) \
					or n.y < int(bounds[1]) or n.y > int(bounds[3]):
				continue
			if seen.has(n):
				continue
			if not fd.is_free(_center([n.x, n.y])):
				continue
			seen[n] = true
			q.append(n)
	return seen