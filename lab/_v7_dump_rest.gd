extends SceneTree

## v7 探针：导出**引擎口径**的非崖实心矩形（院子算在里面，崖不算）。
##
## 为什么另起一个脚本：v6 的做法是 `lab/_strip_dress.py --strip` 把崖从
## frames.json 里剥出来、跑完 `_dump_solids.gd` 再 --restore。v7 时 strip 已经
## 跑不动了（a1 形状数组第 12272 字节处有一处 v6 期遗留的多缩进，rebuild 的
## 格式猜测断言当场失败），而 strip 会顺带把 frames.json 那一行的空白也改掉。
## 这里改成**内存里过滤**：读 data/frames.json 原文，把 label=="崖" 的 shape
## 剔掉再交给 FrameData，文件本身一个字节都不动。
##
## 输出沿用 lab/_solids_<fid>.json 这个文件名（语义 = 引擎口径的非崖实心），
## 这样 lab/_v6_verify_ring.py 的 ENGINE_REST 一行都不用改。
##
## 跑法：cmd /c lab\_run.cmd lab\_out_rest.txt -s res://lab/_v7_dump_rest.gd

const FrameData = preload("res://scripts/frame_data.gd")


func _init() -> void:
	var raw := FileAccess.get_file_as_string("res://data/frames.json")
	if raw.is_empty():
		print("FAIL read frames.json")
		quit(1)
		return
	var parsed = JSON.parse_string(raw)
	if typeof(parsed) != TYPE_DICTIONARY:
		print("FAIL parse frames.json")
		quit(1)
		return
	var frames: Array = parsed.get("frames", [])
	print("FRAMES=%d" % frames.size())
	for item in frames:
		var src: Dictionary = item
		var kept: Array = []
		var dropped := 0
		for s in src.get("shapes", []):
			var sd: Dictionary = s
			if String(sd.get("label", "")) == "崖":
				dropped += 1
				continue
			kept.append(sd)
		var copy := src.duplicate(true)
		copy["shapes"] = kept
		var fr = FrameData.new()
		fr.setup(copy)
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
			"id": String(fr.id),
			"year": int(fr.year),
			"shapes": kept.size(),
			"solid_rects": rects,
			"hotspots": hots,
		}
		var path := "res://lab/_solids_%s.json" % String(fr.id)
		var f := FileAccess.open(path, FileAccess.WRITE)
		if f == null:
			print("FAIL open %s" % path)
			quit(1)
			return
		f.store_string(JSON.stringify(doc, "  "))
		f.close()
		print("DUMP %s shapes=%d(-崖%d) solid_rects=%d hotspots=%d -> %s"
			% [fr.id, kept.size(), dropped, rects.size(), hots.size(), path])
	print("DUMP_OK")
	quit(0)