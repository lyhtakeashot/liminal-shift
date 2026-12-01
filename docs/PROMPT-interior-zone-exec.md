# 室内/户外语义修正（ROUND-4 A 线）

> 白名单：`scripts/world_view.gd`、`scripts/house_shape.gd`、`_ref/houses/houses_data.json`、
> `_mdtest/interior_zone_check.gd`（新建）、`lab/_yard_probe.gd`（可改）、`lab/_grid_dump.gd`（可改）、
> `lab/_room_probe.gd`（可改）、`lab/_run_*.cmd`（可加）、`docs/FEEDBACK-interior-zone.md`（新建）。
> 禁区：`scripts/camera_rig.gd`（另一条线在改）、`scripts/main.gd`、`scripts/timeline.gd`、
> `scripts/frame_data.gd`、`assets/**`、`data/frames.json`、`scripts/player.gd`。**不许 push。**

## 0. 现状事实（我已实测，别重复探索）

`scripts/world_view.gd`：

- `_player_inside(data, hpos)` 取 `_inside_cells_of(data)`（key = `id|sealed_cells.size()`，带缓存）判格。
- `_build_inside_cells()`：先收 `'.'/'D'/'G'`；再从地皮外沿 BFS **只走 `' '`**（`#`/`.`/`D`/`G` 全当墙），
  「走不进来的空地」当天井补进室内。
- 房顶：`_draw_roof()` 一类逻辑按 `interior_house` 决定显隐；进屋时四周画纯黑遮罩（`_iv_curtain`）。

`shen_a5` 的 `grid_of()` 实测（`lab/_grid_dump.gd` 可复现）：天井是 `x13..19, y15..21` 的
**空格**，四周 `x12/x20` 是 `#`、`y14/y22` 整行是 `#` ⇒ 被墙完全围死。

**现象 1（用户）**：走到天井中心仍然「鬼畜」（画面/相机抖动）。
我的探针 `lab/_yard_probe.gd` 在 y=18 这一行逐格传送到 x=12..24，打印 `world.interior_house`：
```
cx=13 inside=shen_a5   cx=14 inside=   ← 空！
cx=15..21 inside=shen_a5
cx=22 inside=          ← 空！
cx=23,24 inside=shen_a5
```
**这说明同一片被围死的天井里，有一部分格子被判成「户外」**，玩家跨那一列时 `interior_house`
每帧翻转 ⇒ 黑幕/房顶/相机频率抖动 = 「鬼畜」。请先写出**确定性证据**（同一格静止 60 帧不翻转、
相邻格翻转），再改。允许怀疑上面探针的 2 帧等待不够（改为每格等 30 帧、并打印 `_inside_cells_of` 是否含该格），
但最终必须给出「原因 + 修法 + 前后对比数字」。

## 1. 连廊算户外（用户第 4 条）

1976 沈家（`shen_a3`）的连廊直接和外部连通，进屋判定却把它当室内 ⇒ 走到连廊就触发镜头偏移。
`rooms` 里连廊长这样（实测）：
```
[6, 12, 8, 22, '西连廊', 'hall']  [19, 12, 21, 22, '东连廊', 'hall']
[10, 12, 10, 22, '凹廊·西', 'hall'] [17, 12, 17, 22, '凹廊·东', 'hall']
[11, 12, 16, 15, '凹廊·北', 'hall']
```
要求：**连廊/凹廊/天井/院子/操场一律算户外**（不进屋、不黑幕、不夹相机、不画房顶）。
实现建议：由 `rooms` 的名字 + `type` 推导出一个「户外房间矩形集合」，在 `_build_inside_cells()` 里
把它们**从室内集合剔除**（注意剔除后 BFS 的连通性会变，天井可能又变回「户外」——这正是想要的：
天井本来就该是户外、不切开窗黑幕）。**先想清楚语义再动手**：
- 天井是户外 ⇒ 不进屋、不黑幕、不画顶。
- 但「站在天井里能看见四周屋顶」这句要不要做？**不做**，时间不够。

## 2. 操场（用户第 6、7 条）

`school_a5` 的操场 `[1, 19, 36, 28, '操场', 'field']` 目前是室内 ⇒ 有房顶、四周黑、还被当实体。
要求：操场 = 户外 + **不可站立以外什么都不做**（不能是墙/实体），地面按户外画（和马路同一类地面）。
如果「实体」来自 `solid_rects()` 把 `'#'` 之外的东西也算进去，或来自家具矩形，请在反馈里写清是哪一层，
并把 `lab/_room_probe.gd` 对操场的结果贴出来（`reach=?/?`）。

## 3. 房间进不去（用户第 2 条）

`lab/_room_probe.gd` 现在报 `shen_a5` 18 个房间全部 `reach>0`（东厢净房 84/120、倒座客房 81/123
等不足 100% 是家具挡的）。但用户实测「有房间无法进入」⇒ 我的探针口径可能与真实移动不一致
（可能是 22px 碰撞体过不去门洞、或门后紧贴家具）。请用**真实移动**验证：
从院门 `(29,33)` 出发，用 `timeline.move_space()`（或逐格 `solid_free` + 22px 圆）走到每个房间的中心格，
列出走不到的房间 + 卡在第几格 + 卡住的是什么（墙/家具 id）。
若确属门位问题，**只改 `houses_data.json` 的 `doors`**（加门要落在 `'#'` 墙格上，且门内外各 2 格可通行）。

## 4. 门禁（必须新增 + 全绿）

新建 `_mdtest/interior_zone_check.gd`，至少断言：
- Z1：`shen_a5` 天井中心格静止 60 帧 `interior_house` 恒为空（户外），相邻格也不翻转。
- Z2：`shen_a3` 西连廊/凹廊格 `interior_house` 为空；堂屋/卧室仍为 `shen_a3`。
- Z3：`school_a5` 操场中心 `interior_house` 为空，且 `solid` 不含操场格。
- Z4：`lu_a3`（roofless）行为不变。
- Z5：其余 20 栋「房间内仍是室内」逐栋抽一格不变。

## 5. 回归（必须全绿，数字不许变）

```
greybox: REACH_OK=true  standable=9665  to_a5=8241  blocked_at_step=[145,118,768,393]  band 240/240
scene_bake 3612/0   interior ALL PASS   interior_ring 8/0   house_variant 41/0   roofless 17/0
door_walk 71/113/0  furn_check 176/0    asset_draw 0   phasing 0/0   sort 0   npc 0
```
跑法固定（PowerShell 直接重定向会毁文件，Godot 也不能用 `&` 调用）：
```
cd D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/<名字>.gd > lab\_o.txt 2>&1"
```
（`>` 重定向一律走 `cmd /c`；写文件一律用 `edit`/`write` 工具，禁用 PowerShell 的 `Set-Content`/`-replace`，会按 ANSI 毁 UTF-8。）
若上一个 Godot 进程被 kill，先 `Get-Process godot* | Stop-Process -Force` 再跑，否则会挂在工程锁上。

## 6. 交付

1. 一次提交一条命令：`git add <路径> && git commit -m "..." -- <路径>`。禁止 `commit -a`/`amend`/`reset`/`stash`。
2. `docs/FEEDBACK-interior-zone.md`：现象 → 证据（前后数字）→ 改法 → 遗留。
3. 不许动 `scripts/camera_rig.gd`（另一条线在改缩放），需要它配合就在反馈里写清要什么接口。
