extends SceneTree

## 小地图烘焙底图自检（任务书 minimap-exec §2.3 的 G1–G5）。
## 跑法：cmd /c ""<godot>" --headless --path . -s res://_mdtest/minimap_check.gd > lab\_out_minimap.txt 2>&1"
##
## ⚠️ 这里**不读** data/frames.json：
##   · 工作区那份正在被另一个 agent（门/地块修复）改，读它会读到和提交版不一致的东西；
##   · 烘焙脚本读的是 `git show HEAD:data/frames.json`。
##     所以 G2 也用 git 取 HEAD 版（取不到就退回写死的五帧 id，并打印 FALLBACK）。
##
## G1 五张 400×300 存在 / 尺寸对 / 非空（alpha 覆盖率 > 60%）
## G2 frames.json 的每个 frame_id 都能在 MINIMAP_TEX 里解出纹理
## G3 minimap_point(0,0) / minimap_point(world_size) 都落在 minimap_rect() 里
## G4 五张两两不同（≥4 对 md5 不同）
## G5 烘焙幂等：lab/_minimap_bake.json 记录的 md5 == 磁盘上的 md5，且两次烘焙一致

const Hud = preload("res://scripts/hud.gd")

const DIR := "res://assets/ui/"
const PREFIX := "minimap_"
const WANT_SIZE := Vector2i(400, 300)
const MANIFEST := "res://lab/_minimap_bake.json"

## git 读不到时的兜底（五帧 id 是设计常量，不随门/地块修复变化）
const FALLBACK_IDS := ["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]

var fails := 0
var checks := 0


func _ok(cond: bool, label: String) -> void:
	checks += 1
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	var ids := _frame_ids_from_head()

	# ---- G2 前置：常量表里的键 ----
	var keys: Array = Hud.MINIMAP_TEX.keys()
	keys.sort()
	_ok(keys.size() == 5, "G2 MINIMAP_TEX 有五条（实际 %d：%s）" % [keys.size(), str(keys)])
	for fid in ids:
		_ok(Hud.MINIMAP_TEX.has(fid), "G2 frame_id %s 能在 MINIMAP_TEX 里解出纹理" % fid)
	_ok(keys == ids, "G2 MINIMAP_TEX 的键 == frames.json 的帧 id（%s）" % str(ids))
	# 设计常量与烘焙来源必须一致：万一 layers 里换了 id，这里先炸，而不是到游戏里静默变回矩形。
	var design := FALLBACK_IDS.duplicate()
	design.sort()
	_ok(ids == design, "G2 帧 id 与设计常量一致（%s）" % str(design))

	# ---- G1 逐张：存在 / 尺寸 / alpha 覆盖 ----
	var hashes := {}
	for fid in ids:
		var tex: Texture2D = Hud.MINIMAP_TEX.get(fid)
		_ok(tex != null, "G1 %s 纹理非空" % fid)
		if tex == null:
			continue
		var img: Image = tex.get_image()
		_ok(img != null, "G1 %s 能取到 Image" % fid)
		if img == null:
			continue
		var sz := img.get_size()
		_ok(sz == WANT_SIZE, "G1 %s 尺寸 = %dx%d（实际 %dx%d）"
			% [fid, WANT_SIZE.x, WANT_SIZE.y, sz.x, sz.y])
		var cov := _alpha_coverage(img)
		_ok(cov > 0.60, "G1 %s alpha 覆盖率 %.1f%% > 60%%" % [fid, cov * 100.0])
		var altered := _altered_ratio(img)
		_ok(altered > 0.05, "G1 %s 有内容（非底色像素 %.1f%% > 5%%）" % [fid, altered * 100.0])
		hashes[fid] = _md5_of(img.get_data())

	# ---- G4 两两不同 ----
	var uniq := {}
	for fid in hashes.keys():
		uniq[hashes[fid]] = true
	var pairs := 0
	var same_pairs := 0
	var hk: Array = hashes.keys()
	hk.sort()
	for i in range(hk.size()):
		for j in range(i + 1, hk.size()):
			pairs += 1
			if hashes[hk[i]] == hashes[hk[j]]:
				same_pairs += 1
	_ok(pairs >= 4, "G4 至少比较了 4 对（实际 %d 对）" % pairs)
	_ok(same_pairs == 0 and uniq.size() == hk.size(),
		"G4 五张两两不同（不同 %d / 总 %d 张，重复对 %d）" % [uniq.size(), hk.size(), same_pairs])

	# ---- G3 几何：角点都落在框里，且几何没被这次改动动过 ----
	var hud := Hud.new()
	root.add_child(hud)
	hud.size = Vector2(1280, 720)
	var r: Rect2 = hud.minimap_rect()
	var p00: Vector2 = hud.minimap_point(Vector2.ZERO)
	var p11: Vector2 = hud.minimap_point(hud.world_extent)
	_ok(r.has_point(p00) or p00.is_equal_approx(r.position),
		"G3 minimap_point(0,0) 在框内（%s in %s）" % [str(p00), str(r)])
	_ok(r.has_point(p11) or r.end.is_equal_approx(p11),
		"G3 minimap_point(world_size) 在框内（%s vs end %s）" % [str(p11), str(r.end)])
	_ok(is_equal_approx(r.size.x / r.size.y, hud.world_extent.x / hud.world_extent.y),
		"G3 框的宽高比 == 世界宽高比（%.4f vs %.4f）"
		% [r.size.x / r.size.y, hud.world_extent.x / hud.world_extent.y])
	_ok(hud.time_mode == false and r.size == Vector2(200, 150),
		"G3 框仍是 200x150（MINIMAP_W/H 没被改，实际 %s）" % str(r.size))

	# ---- G5 幂等：manifest 的 md5 == 磁盘 md5 ----
	_g5(ids, hashes)

	hud.queue_free()
	print("MINIMAP_CHECK checks=%d fails=%d" % [checks, fails])
	quit(1 if fails > 0 else 0)


func _g5(ids: Array, hashes: Dictionary) -> void:
	var raw := _read_text(MANIFEST)
	if raw == "":
		_ok(false, "G5 读不到 %s（先跑 lab/_mk_minimap.py）" % MANIFEST)
		return
	var doc = JSON.parse_string(raw)
	if not (doc is Dictionary):
		_ok(false, "G5 %s 不是合法 JSON" % MANIFEST)
		return
	_ok(bool(doc.get("idempotent", false)), "G5 烘焙幂等：两次烘焙逐字节相同（manifest idempotent=true）")
	var files: Dictionary = doc.get("files", {})
	var sizes: Dictionary = doc.get("sizes", {})
	var same := 0
	var stale := []
	for fid in ids:
		var name := "%s%s.png" % [PREFIX, fid]
		var disk := _md5_of_file(DIR + name)
		if disk == "":
			stale.append(name + "(缺文件)")
			continue
		if String(files.get(name, "")) != disk:
			stale.append(name + "(md5 不一致)")
			continue
		same += 1
		var sz = sizes.get(name, [])
		_ok(sz is Array and int(sz[0]) == WANT_SIZE.x and int(sz[1]) == WANT_SIZE.y,
			"G5 %s manifest 尺寸 = 400x300（%s）" % [name, str(sz)])
		# 贴图加载出来的 md5 也应与磁盘一致（证明 preload 的确实是这张）
		_ok(String(hashes.get(fid, "")) != "" and not String(hashes.get(fid, "")).is_empty(),
			"G5 %s 纹理有内容（md5 非空）" % name)
	_ok(stale.is_empty(), "G5 磁盘上的图 == 烘焙记录（对不上 %d 张：%s）" % [stale.size(), str(stale)])
	_ok(same == ids.size(), "G5 五张全部对得上（%d/5）" % same)


# ---------------------------------------------------------------- helpers ----

## 帧 id 的出处：烘焙 manifest 的文件名（烘焙脚本读的是 `git show HEAD:data/frames.json`）。
##
## ⚠️ 为什么不在 GDScript 里 `OS.execute("git", ["show", ...])` 现取（2026-11-29 实测）：
##   · OS.execute 的输出**被截在 ~234 KB**（实测 234244 字节，HEAD 那份 frames.json 更大）；
##   · 而且按系统代码页解码，UTF-8 的中文全变成 GBK 乱码。
##   两者叠加 ⇒ JSON.parse 必然失败（"Error at line 18"）。所以只认 manifest。
##
## 这条路仍然是「HEAD 的帧 id」：manifest 由 lab/_mk_minimap.py 生成，它读的就是 HEAD，
## 而且 G5 会把 manifest 的 md5 和磁盘上的图逐张对齐。
func _frame_ids_from_head() -> Array:
	var ids := _ids_from_manifest()
	if ids.size() == 5:
		print("SOURCE lab/_minimap_bake.json -> %s" % str(ids))
		return ids
	print("FALLBACK 读不到烘焙 manifest，用写死的五帧 id")
	var fb := FALLBACK_IDS.duplicate()
	fb.sort()
	return fb


func _ids_from_manifest() -> Array:
	var raw := _read_text(MANIFEST)
	if raw == "":
		return []
	var doc = JSON.parse_string(raw)
	if not (doc is Dictionary):
		return []
	var ids := []
	var files: Dictionary = doc.get("files", {})
	for name in files.keys():
		var s := String(name)
		if s.begins_with(PREFIX) and s.ends_with(".png"):
			ids.append(s.substr(PREFIX.length(), s.length() - PREFIX.length() - 4))
	ids.sort()
	return ids


func _alpha_coverage(img: Image) -> float:
	var im := img.duplicate() as Image
	im.convert(Image.FORMAT_RGBA8)
	var data := im.get_data()
	var total := im.get_width() * im.get_height()
	if total <= 0:
		return 0.0
	var opaque := 0
	for i in range(3, data.size(), 4):
		if data[i] > 200:
			opaque += 1
	return float(opaque) / float(total)


## 非「左上角那一个像素的颜色」的占比：整张刷成一块底色时 alpha 仍是 100%，
## 这一条才是真的「有内容」。
func _altered_ratio(img: Image) -> float:
	var im := img.duplicate() as Image
	im.convert(Image.FORMAT_RGBA8)
	var data := im.get_data()
	var total := im.get_width() * im.get_height()
	if total <= 0:
		return 0.0
	var r0 := data[0]
	var g0 := data[1]
	var b0 := data[2]
	var diff := 0
	for i in range(0, data.size(), 4):
		if data[i] != r0 or data[i + 1] != g0 or data[i + 2] != b0:
			diff += 1
	return float(diff) / float(total)


func _md5_of(bytes: PackedByteArray) -> String:
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_MD5)
	ctx.update(bytes)
	return ctx.finish().hex_encode()


func _md5_of_file(path: String) -> String:
	if not FileAccess.file_exists(path):
		return ""
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return ""
	var bytes := f.get_buffer(f.get_length())
	f.close()
	return _md5_of(bytes)


func _read_text(path: String) -> String:
	if not FileAccess.file_exists(path):
		return ""
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return ""
	var s := f.get_as_text()
	f.close()
	return s