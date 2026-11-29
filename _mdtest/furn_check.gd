extends SceneTree
## 家具贴图体检（本轮新增）：只做诊断，不改任何数据。
## 用途：列出 A1–A3 十二栋里「prop_match 命中、但贴图实际画布尺寸 ≠ fw*32 × (fh+1)*32」的家具，
## 供修 alias 条目用（asset_draw_check 只报计数，这里报明细）。

const AssetDraw = preload("res://scripts/asset_draw.gd")
const HouseShape = preload("res://scripts/house_shape.gd")

const TILE := 32.0
const HOUSES := [
	"lu_house", "shen_a1", "mill_a1", "zhou_house",
	"lu_a2", "shen_a2", "mill_a2", "zhou_a2",
	"lu_a3", "shen_a3", "mill_a3", "zhou_a3",
]


func _initialize() -> void:
	var mism := 0
	var matched := 0
	for sid in HOUSES:
		var data := HouseShape.house(sid)
		if data.is_empty():
			print("FURNCHK_NO_HOUSE ", sid)
			continue
		for f in HouseShape.furniture_rects(data, Vector2.ZERO):
			var fd: Dictionary = f
			var r: Rect2 = fd["rect"]
			var fw := int(round(r.size.x / TILE))
			var fh := int(round(r.size.y / TILE))
			var nm := String(fd["name"])
			var e := AssetDraw.prop_match(nm, fw, fh)
			if e.is_empty():
				print("FURNCHK_MISS ", sid, " ", nm, " ", fw, "x", fh)
				continue
			matched += 1
			var path := "res://" + String(e.get("path", ""))
			var tex: Texture2D = AssetDraw.load_asset(path)
			if tex == null:
				print("FURNCHK_NOTEX ", sid, " ", nm, " ", fw, "x", fh, " ", path)
				continue
			var want := Vector2(float(fw) * TILE, (float(fh) + 1.0) * TILE)
			if tex.get_size() != want:
				mism += 1
				print("FURNCHK_MISM ", sid, " ", nm, " want=", want, " got=", tex.get_size(), " ", path)
	print("FURNCHK_DONE matched=", matched, " mism=", mism)
	quit()