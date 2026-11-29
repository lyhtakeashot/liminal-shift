extends SceneTree

## 房屋地面贴图自检（2026-11-29，用户反馈「房屋草皮用的还是草稿色块」）。
## 只回答四件事：
##   1. 五张地板瓦在不在、是不是 32×32（世界 1 像素 = 屏幕 1 像素，不许放大）
##   2. 能不能无缝平铺：末列 == 首列、末行 == 首行（通道差 ≤2）
##   3. 色数 ≤8（配合无渐变、无插值的像素画口径）
##   4. AssetDraw.floor_tex(frame_id) 五帧都拿得到贴图（接线没漏帧）
## 另外冒烟 WorldView._ground_spans()：室内/院子段都有，且 32 对齐（相位）。

const AssetDraw = preload("res://scripts/asset_draw.gd")
const HouseShape = preload("res://scripts/house_shape.gd")
const WorldView = preload("res://scripts/world_view.gd")

const TILE := 32
const MAX_COLORS := 8
const EDGE_TOL := 2

const FRAMES := ["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]
const FLOORS := {
	"a1_1926": "assets/village/scene/floor_a1.png",
	"a2_1951": "assets/village/scene/floor_a2.png",
	"a3_1976": "assets/village/scene/floor_a3.png",
	"a4_2001": "assets/village/scene/floor_a4.png",
	"a5_2026": "assets/village/scene/floor_a5.png",
}

## 冒烟用的两栋（也是这次要出实机截图的两种）。
## 学校整块 lot 都是铺装（base 图里一格草都没有）⇒ 它本来就**不该**有院子段，
## 这里把预期写死，免得以后有人「顺手修」成给操场铺草。
const SMOKE := [
	{"sid": "shen_a4", "pos": Vector2(384, 416), "want_yard": true},
	{"sid": "school", "pos": Vector2(896, 1920), "want_yard": false},
]

var fails := 0


func _ok(cond: bool, label: String) -> void:
	if not cond:
		fails += 1
	print(("PASS " if cond else "FAIL ") + label)


func _init() -> void:
	_call.call_deferred()


func _call() -> void:
	for fid in FRAMES:
		_check_tile(fid, FLOORS[fid])
		_check_wired(fid)
	for s in SMOKE:
		_check_spans(String(s["sid"]), s["pos"], bool(s["want_yard"]))
	print("FLOOR_TEX_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


## ① 存在 + 尺寸   ② 四边无缝   ③ 色数
func _check_tile(fid: String, rel: String) -> void:
	var path := "res://" + rel
	_ok(ResourceLoader.exists(path), "%s exists %s" % [fid, rel])
	var img := _image(path)
	if img == null:
		_ok(false, "%s readable" % fid)
		return
	_ok(img.get_width() == TILE and img.get_height() == TILE,
		"%s size %dx%d" % [fid, img.get_width(), img.get_height()])
	_ok(img.get_format() in [Image.FORMAT_RGB8, Image.FORMAT_RGBA8],
		"%s format=%d (raw 8bit)" % [fid, img.get_format()])

	# 左/右首末列、上/下首末行：平铺时这两条边会贴在一起，差 >2 就看得见缝
	var dx := 0
	var dy := 0
	for y in TILE:
		dx = maxi(dx, _diff(img.get_pixel(0, y), img.get_pixel(TILE - 1, y)))
	for x in TILE:
		dy = maxi(dy, _diff(img.get_pixel(x, 0), img.get_pixel(x, TILE - 1)))
	_ok(dx <= EDGE_TOL, "%s seamless L/R maxdiff=%d" % [fid, dx])
	_ok(dy <= EDGE_TOL, "%s seamless T/B maxdiff=%d" % [fid, dy])

	var n := _colors(img)
	_ok(n <= MAX_COLORS, "%s colors=%d (<=%d)" % [fid, n, MAX_COLORS])


## ④ 接线：五帧都能取到地板瓦（缺一帧 = 那一代房子退回色块）
func _check_wired(fid: String) -> void:
	var t: Texture2D = AssetDraw.floor_tex(fid)
	_ok(t != null, "%s AssetDraw.floor_tex != null" % fid)
	if t != null:
		_ok(t.get_width() == TILE and t.get_height() == TILE,
			"%s floor_tex size %dx%d" % [fid, t.get_width(), t.get_height()])


## ⑤ 段冒烟：室内段、院子段都非空，且全部 32 对齐（否则相邻房间接缝错位）
func _check_spans(sid: String, pos: Vector2, want_yard: bool) -> void:
	var data := HouseShape.house(sid)
	if data.is_empty():
		_ok(false, "%s house data" % sid)
		return
	var cells := WorldView._ground_spans(sid, data, pos)
	var fs: Array = cells["floor"]
	var ys: Array = cells["yard"]
	_ok(fs.size() > 0, "%s floor spans=%d" % [sid, fs.size()])
	_ok((ys.size() > 0) == want_yard,
		"%s yard spans=%d (want_yard=%s)" % [sid, ys.size(), want_yard])
	var aligned := true
	var fc := 0
	var yc := 0
	for sp in fs:
		var r: Rect2 = sp
		if int(r.position.x) % TILE != 0 or int(r.position.y) % TILE != 0 \
				or int(r.size.x) % TILE != 0 or int(r.size.y) != TILE:
			aligned = false
		fc += int(r.size.x) * int(r.size.y) / (TILE * TILE)
	for sp in ys:
		var r2: Rect2 = sp
		if int(r2.position.x) % TILE != 0 or int(r2.position.y) % TILE != 0 \
				or int(r2.size.x) % TILE != 0 or int(r2.size.y) != TILE:
			aligned = false
		yc += int(r2.size.x) * int(r2.size.y) / (TILE * TILE)
	_ok(aligned, "%s spans 32px aligned" % sid)
	# `fl` / `yd` 逐格集合必须与段数一致（`_draw_art_wall_strips` 靠它避让，
	# 一旦集合的坐标系跟段不一致，前景重贴就会把地面瓦盖回草稿色）
	_ok(int((cells.get("fl", {}) as Dictionary).size()) == fc,
		"%s fl cell set %d == %d" % [sid, (cells.get("fl", {}) as Dictionary).size(), fc])
	_ok(int((cells.get("yd", {}) as Dictionary).size()) == yc,
		"%s yd cell set %d == %d" % [sid, (cells.get("yd", {}) as Dictionary).size(), yc])
	print("INFO %s floor_cells=%d yard_cells=%d spans=%d+%d" % [
		sid, fc, yc, fs.size(), ys.size()])
	if sid == "shen_a4":
		_check_courtyard(data, pos, ys, fs)


## 沈家天井（`[14,14,22,22,'天井','yard']`）：base 图里按 grass 画，
## 所以 81 格**每一格**都得进院子段，否则那一块还是草稿平涂草。
func _check_courtyard(data: Dictionary, pos: Vector2, ys: Array, fs: Array) -> void:
	var T := float(TILE)
	var covered := 0
	var total := 0
	for j in range(14, 23):
		for i in range(14, 23):
			total += 1
			var p := Vector2(pos.x + float(i) * T, pos.y + float(j) * T)
			for sp in ys:
				var r: Rect2 = sp
				if r.has_point(p + Vector2(T * 0.5, T * 0.5)):
					covered += 1
					break
	_ok(covered == total, "shen_a4 courtyard cells tiled %d/%d" % [covered, total])
	# 整张掩码打出来：F=室内地板  y=院子草皮  .=都不铺（走 base 图原样）
	var rows: Array = []
	for j in range(0, 36):
		var line := ""
		for i in range(0, 36):
			var p := Vector2(pos.x + float(i) * T, pos.y + float(j) * T)
			var ch := "."
			for sp in ys:
				var r: Rect2 = sp
				if r.has_point(p + Vector2(T * 0.5, T * 0.5)):
					ch = "y"
					break
			if ch == ".":
				for sp in fs:
					var r2: Rect2 = sp
					if r2.has_point(p + Vector2(T * 0.5, T * 0.5)):
						ch = "F"
						break
			line += ch
		rows.append(line)
	print("MASK shen_a4 (36x36, F=floor y=yard .=base):")
	for j in range(0, 36):
		print("M%02d %s" % [j, rows[j]])


func _image(path: String) -> Image:
	# 先走游戏实际用的那条路（import 过的贴图），取不到再直接读 png
	var t: Texture2D = AssetDraw.load_asset(path)
	if t != null:
		return t.get_image()
	return Image.load_from_file(path)


func _diff(a: Color, b: Color) -> int:
	return maxi(absi(a.r8 - b.r8), maxi(absi(a.g8 - b.g8), absi(a.b8 - b.b8)))


func _colors(img: Image) -> int:
	var seen := {}
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			seen[(c.r8 << 16) | (c.g8 << 8) | c.b8] = true
	return seen.size()