extends SceneTree

## v3 台地门禁（NEW-1 / NEW-2 / NEW-3），三座台地逐座判
##
## NEW-1  顶面 5 点 is_walkable()==true（顶面是能站上去的平地，一个字都不画）
## NEW-2  从主路带上的格子 BFS 能走到台地顶面中心（坡道真能上）
## NEW-3  崖带 5 点 is_walkable()==false（悬崖边挡人）
##
## 判定一律走 Timeline.is_walkable()（= timeline.gd 的 in_world + is_free），
## 不用 Python 复刻 —— 这一条要证明的是引擎自己怎么判。
##
## ⚠️ 五帧共用同一套台地几何 ⇒ NEW-1/3 逐帧判；NEW-2 的 BFS 只走「五帧都能站」的格子。
##
## 常量由 `python lab/_dress_v3.py --gates` 生成（崖带点是排序后等距抽样的 5 个带内格）。
##
## 跑法： godot --headless --path . -s res://_mdtest/dress_plateau_check.gd

const Timeline = preload("res://scripts/timeline.gd")

const TILE := 32.0
const GW := 150
const GH := 112

const PLATEAUS := [
	{"name": "西南台地", "top": [[6, 101], [12, 101], [15, 97], [4, 97], [14, 105]],
		"cliff": [[0, 90], [14, 91], [21, 109], [29, 100], [30, 105]],
		"ramp_gap": [9, 90, 12, 91], "goal": [12, 101], "start": [15, 50]},
	{"name": "东南台地", "top": [[134, 100], [140, 100], [143, 96], [132, 96], [141, 104]],
		"cliff": [[119, 93], [120, 99], [129, 89], [135, 89], [149, 90]],
		"ramp_gap": [139, 89, 142, 90], "goal": [140, 100], "start": [140, 50]},
	{"name": "东北台地", "top": [[130, 30], [136, 30], [142, 30], [130, 26], [136, 32]],
		"cliff": [[122, 27], [126, 36], [133, 35], [143, 24], [149, 36]],
		"ramp_gap": [136, 23, 139, 24], "goal": [136, 30], "start": [137, 46]},
]


func _cell_center(c: Array) -> Vector2:
	return Vector2(float(c[0]) * TILE + TILE * 0.5, float(c[1]) * TILE + TILE * 0.5)


func _init() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FAIL load_frames")
		quit(1)
		return

	var ids: Array = []
	for f in tl.frames:
		ids.append(String(f.id))

	# ---- 逐帧可站表 ----
	var grids: Array = []
	for i in ids.size():
		tl.index = i
		var g: Array = []
		for gy in GH:
			var row: Array = []
			for gx in GW:
				row.append(tl.is_walkable(_cell_center([gx, gy])))
			g.append(row)
		grids.append(g)
		var standable := 0
		for row in g:
			for v in row:
				if v:
					standable += 1
		print("FRAME %s index=%d standable=%d" % [ids[i], i, standable])

	# ---- 五帧都能站的格子 ----
	var ok_grid: Array = []
	for gy in GH:
		var row: Array = []
		for gx in GW:
			var v := true
			for i in ids.size():
				if not grids[i][gy][gx]:
					v = false
					break
			row.append(v)
		ok_grid.append(row)

	var fails := 0
	var checks := 0
	var dirs := [[1, 0], [-1, 0], [0, 1], [0, -1]]

	for p in PLATEAUS:
		var nm := String(p["name"])
		# NEW-1
		var top_bad: Array = []
		for c in p["top"]:
			checks += ids.size()
			for i in ids.size():
				if not grids[i][c[1]][c[0]]:
					top_bad.append("%s@%s" % [str(c), ids[i]])
		# NEW-3
		var cliff_bad: Array = []
		for c in p["cliff"]:
			checks += ids.size()
			for i in ids.size():
				if grids[i][c[1]][c[0]]:
					cliff_bad.append("%s@%s" % [str(c), ids[i]])
		# NEW-2：BFS（只走五帧都能站的格子）
		var start: Array = p["start"]
		var goal: Array = p["goal"]
		var dist := {}
		var queue: Array = [start]
		dist["%d,%d" % [start[0], start[1]]] = 0
		var head := 0
		while head < queue.size():
			var cur: Array = queue[head]
			head += 1
			if cur[0] == goal[0] and cur[1] == goal[1]:
				break
			for d in dirs:
				var nx: int = cur[0] + d[0]
				var ny: int = cur[1] + d[1]
				if nx < 0 or ny < 0 or nx >= GW or ny >= GH:
					continue
				if not ok_grid[ny][nx]:
					continue
				var nk := "%d,%d" % [nx, ny]
				if dist.has(nk):
					continue
				dist[nk] = int(dist["%d,%d" % [cur[0], cur[1]]]) + 1
				queue.append([nx, ny])
		var reach: bool = dist.has("%d,%d" % [goal[0], goal[1]])
		var steps := int(dist.get("%d,%d" % [goal[0], goal[1]], -1))
		checks += 1

		if not top_bad.is_empty():
			fails += top_bad.size()
		if not cliff_bad.is_empty():
			fails += cliff_bad.size()
		if not reach:
			fails += 1
		print("%s top_ok=%s cliff_ok=%s ramp=(%d,%d)->(%d,%d) start=%s goal=%s reached=%s steps=%d" % [
			nm, top_bad.is_empty(), cliff_bad.is_empty(),
			p["ramp_gap"][0], p["ramp_gap"][1], p["ramp_gap"][2], p["ramp_gap"][3],
			str(start), str(goal), reach, steps])
		if not top_bad.is_empty():
			print("  NEW1_BAD %s" % str(top_bad.slice(0, 8)))
		if not cliff_bad.is_empty():
			print("  NEW3_BAD %s" % str(cliff_bad.slice(0, 8)))

	var ok := fails == 0
	print("DRESS_PLATEAU_OK=%s" % ok)
	print("DRESS_PLATEAU_DONE fails=%d checks=%d" % [fails, checks])
	quit(0 if ok else 2)