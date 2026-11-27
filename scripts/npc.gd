extends RefCounted

## NPC 站位表（N2 §4.2）：**纯数据层**。
## 只做一件事：把 data/npc.json 读成 [{frame, id, pos: Vector2, facing}]。
##   - 不 preload 场景、不建节点、不引 physics（NPC 不参与碰撞：不进 frame_data 的 solid_rects，
##     也不进 main.gd 的 is_free 判定 —— 所以「撞不到 NPC」是结构性的，不是靠代码记得跳过）。
##   - 画法在 world_view.gd 的 _draw_npc()；本文件不认识渲染，也不知道屏幕在哪。
##   - 数据由 lab/_npc_place.py 按 PROMPT-npc-exec.md §4.4 确定性生成，**不要手改 json**。
##
## 容错口径（§4.2）：任何一条不合法 → push_warning + 跳过该条，**不崩**；
## 文件缺失 / JSON 坏了 → 返回空数组，NPC 只是不显示，游戏照跑。

const PATH := "res://data/npc.json"

## 五帧（frames.json 的 id）与六个人物（npc.md §1）。顺序即 ids() 的返回顺序。
const FRAMES := ["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]
const IDS := ["w1", "w2", "m1", "m2", "w3", "m3"]


## 六个合法人物 id（副本：调用方拿去改也污染不到常量）。
static func ids() -> Array:
	return IDS.duplicate()


## 读站位表。返回 Array[Dictionary]：{frame: String, id: String, pos: Vector2, facing: String}
## pos 是**脚底中心**像素坐标（与 player_pos 同口径，见 world_view 排序键）。
static func load_all() -> Array:
	var out: Array = []
	if not FileAccess.file_exists(PATH):
		push_warning("NpcData: 找不到 %s，NPC 不显示" % PATH)
		return out
	var f := FileAccess.open(PATH, FileAccess.READ)
	if f == null:
		push_warning("NpcData: %s 打不开（%d），NPC 不显示" % [PATH, FileAccess.get_open_error()])
		return out
	var txt := f.get_as_text()
	f.close()
	var parsed: Variant = JSON.parse_string(txt)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_warning("NpcData: %s 不是合法 JSON 对象，NPC 不显示" % PATH)
		return out
	var raw: Variant = (parsed as Dictionary).get("npcs", [])
	if typeof(raw) != TYPE_ARRAY:
		push_warning("NpcData: %s 的 npcs 不是数组，NPC 不显示" % PATH)
		return out
	var seen := {}
	for item in (raw as Array):
		if typeof(item) != TYPE_DICTIONARY:
			push_warning("NpcData: 跳过一条非对象条目")
			continue
		var d: Dictionary = item
		var fr := String(d.get("frame", ""))
		if not FRAMES.has(fr):
			push_warning("NpcData: 跳过未知帧 '%s'" % fr)
			continue
		var nid := String(d.get("id", ""))
		if not IDS.has(nid):
			push_warning("NpcData: 跳过非法人物 id '%s'（帧 %s）" % [nid, fr])
			continue
		var p: Variant = d.get("pos", null)
		if typeof(p) != TYPE_ARRAY or (p as Array).size() != 2 \
				or not _is_num((p as Array)[0]) or not _is_num((p as Array)[1]):
			push_warning("NpcData: 跳过 pos 不合法的条目（帧 %s / %s）" % [fr, nid])
			continue
		var key := fr + "|" + nid
		if seen.has(key):
			push_warning("NpcData: 跳过重复条目（帧 %s / %s）" % [fr, nid])
			continue
		seen[key] = true
		out.append({
			"frame": fr,
			"id": nid,
			"pos": Vector2(float((p as Array)[0]), float((p as Array)[1])),
			# facing 不在 §4.2 的校验清单里：缺省/拼错一律按 left（安静归一，不刷警告）
			"facing": "right" if String(d.get("facing", "left")) == "right" else "left",
		})
	return out


static func _is_num(v: Variant) -> bool:
	return typeof(v) == TYPE_INT or typeof(v) == TYPE_FLOAT
