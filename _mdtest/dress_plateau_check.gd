extends SceneTree

## v2 台地门禁（NEW-1 / NEW-2 / NEW-3）
##
## 任务书 v2 规格第 7 条：
##   NEW-1  台地中心 5 点 is_walkable()==true（顶面是能站上去的平地）
##   NEW-2  从台地外的主路边 BFS 能走到台地中心（坡道真能上）
##   NEW-3  崖带 5 点 is_walkable()==false（悬崖边挡人）
##
## 判定一律走 Timeline.is_walkable()（= timeline.gd 的 in_world + is_free），
## 不用 Python 复刻 —— 这一条要证明的是引擎自己怎么判。
##
## ⚠️ 五帧共用同一套台地几何 ⇒ NEW-1/2/3 都要求在**全部 5 帧**成立：
##   NEW-1/3 逐帧判；NEW-2 的 BFS 只走「五帧都能站」的格子（切帧也不会掉下去）。
##
## 跑法： godot --headless --path . -s res://_mdtest/dress_plateau_check.gd

const Timeline = preload("res://scripts/timeline.gd")

const TILE := 32.0
const GW := 150
const GH := 112

## 台地几何（与 lab/_dress_v2.py 的 PLATEAUS 逐格对应）
const PLATEAU := {
	"name": "东岭台地",
	"x0": 110, "y0": 23, "x1": 133, "y1": 36,   # 顶面格范围（含两端）
	"cx": 121, "cy": 29,                          # 顶面中心格
	"ramp_gy0": 28, "ramp_gy1": 31,               # 东坡 4 格缺口
}
## 顶面 5 点（中心 + 东西南北各 4 格）
const TOP_POINTS := [[117, 29], [121, 29], [125, 29], [121, 27], [121, 31]]
## 崖带 5 点（北 2 点、西 2 点、南 1 点）
const CLIFF_POINTS := [[120, 24], [120, 25], [111, 29], [112, 29], [120, 35]]
## NEW-2 起点：主路带上的一个格子（gy46 起是五帧都有的东西主路）
const ROAD_START := [137, 46]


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

	# ---- NEW-1 / NEW-3 ----
	var fails := 0
	var top_bad: Array = []
	for c in TOP_POINTS:
		for i in ids.size():
			if not grids[i][c[1]][c[0]]:
				top_bad.append("%s@%s" % [str(c), ids[i]])
				fails += 1
	var cliff_bad: Array = []
	for c in CLIFF_POINTS:
		for i in ids.size():
			if grids[i][c[1]][c[0]]:
				cliff_bad.append("%s@%s" % [str(c), ids[i]])
				fails += 1
	print("NEW1_TOP_WALKABLE=%s bad=%s" % [top_bad.is_empty(), str(top_bad.slice(0, 8))])
	print("NEW3_CLIFF_BLOCKED=%s bad=%s" % [cliff_bad.is_empty(), str(cliff_bad.slice(0, 8))])

	# ---- NEW-2：BFS（只走「五帧都能站」的格子）----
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

	var start: Array = ROAD_START
	var goal: Array = [int(PLATEAU["cx"]), int(PLATEAU["cy"])]
	print("NEW2_START=%s walkable=%s  GOAL=%s walkable=%s" % [
		str(start), str(ok_grid[start[1]][start[0]]),
		str(goal), str(ok_grid[goal[1]][goal[0]])])

	var dist := {}
	var queue: Array = []
	var sk := "%d,%d" % [start[0], start[1]]
	dist[sk] = 0
	queue.append(start)
	var head := 0
	var dirs := [[1, 0], [-1, 0], [0, 1], [0, -1]]
	while head < queue.size():
		var cur: Array = queue[head]
		head += 1
		var ck := "%d,%d" % [cur[0], cur[1]]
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
			dist[nk] = int(dist[ck]) + 1
			queue.append([nx, ny])

	var gk := "%d,%d" % [goal[0], goal[1]]
	var reach := dist.has(gk)
	print("NEW2_PATH_REACHED=%s step_tiles=%d" % [reach, int(dist.get(gk, -1))])
	if not reach:
		fails += 1

	var ok := fails == 0 and reach
	print("DRESS_PLATEAU_OK=%s" % ok)
	print("DRESS_PLATEAU_DONE fails=%d checks=%d" % [fails, ids.size() * (TOP_POINTS.size() + CLIFF_POINTS.size()) + 1])
	quit(0 if ok else 2)