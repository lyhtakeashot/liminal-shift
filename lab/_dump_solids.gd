extends SceneTree

## dress v5 探针：把**引擎口径**的实心矩形与热点全量导出成 JSON。
##
## 为什么必须走引擎：房屋的真实占地不是 frames.json 里那个 pos 点，而是
## HouseShape.solid_rects(hdata, pos) 用 _ref/houses/houses_data.json 的
## wings/partitions/doors 展开出来的马蹄印。v4 只查 pos 点，于是 shen_a1 被西山体盖住。
## 这里直接把 FrameData 算完的 fr.solid_rects 原样吐出，Python 侧不必自己解析房子几何
## （v5 的禁入图就建立在这份数据上）。
##
## 跑法（这台机器唯一可用的姿势）：
##   cmd /c ""D:\steam\...\godot.windows.opt.tools.64.exe" --headless --path . ^
##        -s res://lab/_dump_solids.gd > lab\_out_dump.txt 2>&1"
## ！！跑之前要先把 frames.json 里的 v4 山体/空房删掉（lab/_strip_dress.py --strip），
## 否则导出的 solid_rects 里含山体自己，成了循环论证。

const Timeline = preload("res://scripts/timeline.gd")


func _init() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FAIL load_frames")
		quit(1)
		return
	print("WORLD=%s" % str(tl.world_size))
	for i in tl.frames.size():
		var fr = tl.frames[i]
		var id := String(fr.id)
		var rects: Array = []
		for r in fr.solid_rects:
			rects.append([r.position.x, r.position.y, r.size.x, r.size.y])
		var hots: Array = []
		for h in fr.hotspots:
			var p: Vector2 = h["pos"]
			hots.append({
				"pos": [p.x, p.y],
				"title": String(h.get("title", "")),
				"reach": float(h.get("reach", 68.0)),
			})
		var doc := {
			"id": id,
			"year": int(fr.year),
			"shapes": fr.shapes.size(),
			"solid_rects": rects,
			"hotspots": hots,
		}
		var path := "res://lab/_solids_%s.json" % id
		var f := FileAccess.open(path, FileAccess.WRITE)
		if f == null:
			print("FAIL open %s" % path)
			quit(1)
			return
		f.store_string(JSON.stringify(doc, "  "))
		f.close()
		print("DUMP %s shapes=%d solid_rects=%d hotspots=%d -> %s"
			% [id, fr.shapes.size(), rects.size(), hots.size(), path])
	print("DUMP_OK")
	quit(0)