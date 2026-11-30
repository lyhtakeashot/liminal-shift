# 反馈：切轴镜头手感 + 屋内判定（2026-11-30 第三轮）

承接 `docs/PROMPT-round3-exec.md` §A。两件事：**A 切轴平移 0.6s / ease-out cubic**，
**B 站在房屋四角外侧不进屋却触发室内镜头**（真 bug，先取证再改）。

---

## A. 镜头进 / 出时间轴：0.6s，按 delta 累加，ease-out cubic

### 改了什么

`scripts/camera_rig.gd`（+41/−? 行，见 `git diff --stat`）：

| 位置 | 改法 |
|---|---|
| 顶部常量 | 删 `AXIS_IN_SEC := 0.25` / `AXIS_OUT_SEC := 0.45`，改 `AXIS_SEC := 0.6` + `AXIS_EASE_POW := 3.0` |
| `_start_axis_tween()` | `dur` 给缺省值 `AXIS_SEC`、`is_out` 给缺省 `false`：进出共用一条时长，调用点不再各传各的 |
| `set_time_mode()` | 进 / 出两条分支都传 `AXIS_SEC`（进屋不再比出屋快） |
| `_process()` ② | `e = 1.0 - pow(1.0 - k, AXIS_EASE_POW)`（ease-out cubic），时间仍旧 `_axis_t += delta` 累加，不数帧 |

进 / 出对称的理由：0.25s 进、0.45s 出，进屋像被拽、出屋像被拖，中间还夹一个说不清的停顿。
换 ease-out cubic 的理由：smoothstep 前 1/4 行程只走 15.6%，观感是「先发呆再滑」；
ease-out cubic 同一个 1/4 行程已走 57.8%，是「框一下就位、最后一点轻轻落定」。

位移比例实测（`lab/_shots` 三张对照图，`r = |off−from| / |to−from|`）：

| 时刻 | k | ease-out cubic | smoothstep（旧） | 实测 |
|---|---|---|---|---|
| 0.15s | 0.25 | 0.578 | 0.156 | **0.578** |
| 0.30s | 0.50 | 0.875 | 0.500 | **0.875** |
| 0.60s | 1.00 | 1.000 | 1.000 | 到位（36 帧 @60fps，offset 逐位等于终点） |

对照图（窗口模式 `lab/_axis_shot.gd` 拍，1280×720，同一段进轴过渡的连续三帧）：

- `lab/_shots/axis_in_015.png` — 0.15s
- `lab/_shots/axis_in_030.png` — 0.30s
- `lab/_shots/axis_time.png` — 0.60s 到位（玩家正中）

### 门禁跟着改（`_mdtest/camera_axis_check.gd`）

- 常量改从脚本读 `AXIS_SEC` / `AXIS_EASE_POW`，帧数由 `round(AXIS_SEC*60)` 现算，不再写死 15 / 27 帧。
- **T1**：`dur == AXIS_SEC`、**到位帧数 ∈ [36, 38]**、0.15s / 0.30s 两个采样点的位移比例必须落在
  ease-out cubic 的理论值 ±0.03 内（这条就是曲线形状的断言 —— smoothstep 会差 0.4 和 0.37，直接挂）、
  收尾后逐位稳定。
- **T4**：`dur == AXIS_SEC`、帧数同样现算（旧断言是「≤28 帧」，那是 0.45s 时代的数）。
- **T5**：入轴等待从 20 帧改 45 帧（0.6s 时代 20 帧还没走完，`entry_done` 会假挂）。

末行：`CAMERA_AXIS_DONE fails=0 checks=8`。

---

## B. 站在房屋四角外侧不进屋，却触发室内镜头

### 取证（改前，`lab/_interior_ring_probe.gd`）

5 帧 × 19 栋已放置房屋，沿每个 wings 矩形外沿外扩 1 格（8px 一点）扫 9264 个采样点，
另对「wings 矩形内的 ' ' 格（墙角落白）」和「四角外侧 8 点」各扫一遍：

```
PROBE_DONE frames=5 houses=19 ring_samples=9264 ring_true=1831 \
  gap_samples=97 gap_true=93 gap_corner_true=93 corner_samples=160 corner_true=0
```

- **wings 矩形里的 ' ' 空格 97 个，93 个被判成「屋里」**，其中 93 个全是**翼矩形的四角格**
  （例：`mill_a2` 的 `(0,0) (14,0) (0,10) (14,10)`，四个角全部 true）。
- 四角**再往外**一格反而全是 false（`corner_true=0`）—— 所以病灶正好卡在「房子的墙线上」。

### 根因

`HouseShape.grid_of()` 标墙的规则是「非室内格、且有上下左右相邻的室内格」。翼矩形的四个角格
只有**斜向**邻居是室内，四邻都不是，于是它既不是墙也不是室内，分类是 `' '`。而旧判据
`_player_inside()` 用的是 **wings 包围盒 `Rect2.has_point()`**：站在外侧那条墙角线上，
玩家中心正好落在包围盒内 ⇒ 镜头以为你进屋了。院子里（`shen_a3` 前院）本来也是这么误判的。

### 改法（`scripts/world_view.gd`，只动 `_player_inside` + 新增三个直接相关辅助）

判据换成**格分类**：玩家所在格是本栋的室内格 / 门洞格，才算进屋。

| 函数 | 作用 |
|---|---|
| `_build_inside_cells(data)` | `grid_of()` 之后收 `.` / `D` / `G` 三种格；再把**从 lot 外沿走不进来的 `' '` 格**（四邻非墙、从边界 BFS 到不了）判为**天井/院子**收进来 |
| `_inside_cells_of(data)` | 缓存，键 `"%s|%d" % [id, HouseShape.sealed_cells(data).size()]`（与 `wall_render_cells` 同一口径） |
| `_player_inside(data, hpos)` | `Vector2i(floor((player_pos-hpos)/TILE))` 一次字典查表 |
| `_ch_of(grid, i, j)` | 取格分类的小工具（越界返回 `"?"`） |

**天井为什么单列一条规则**：用户明确说过四合院「这一栋独立地图」，天井必须算室内；但任务书里
「`'.'` 格一律算室内，包括天井」这句与数据不符 —— `shen_a4/a5` 天井格实测分类是 `' '` 不是 `'.'`。
所以用「走不进来 ⇒ 天井」这一条把两者分开：天井四周被墙围死、从 lot 边界 BFS 到不了；
而翼角空格永远贴着 lot 外沿（外墙线本身不是别的东西挡着，边界格就是可走格），必然可达 ⇒ 不算室内。
`shen_a3` 那种朝南敞开的前院也因此**保持「院子不算室内」**（`interior_dark_check` 的 O3 就是这条）。

### 取证（改后，同一探针）

```
PROBE_DONE frames=5 houses=19 ring_samples=9264 ring_true=1691 \
  gap_samples=97 gap_true=0 gap_corner_true=0 corner_samples=160 corner_true=0
```

`gap_true 93 → 0`（翼角空格全部不再误判）；`ring_true 1831 → 1691` 剩下的是**真室内**
（一条翼的外沿扫到另一条翼的 `.` 格，四合院尤其多），不是误判。

### 新门禁 `_mdtest/interior_ring_check.gd`

5 帧 × 22 栋（数据里 22 栋，实际放置 20 处实例 / 19 栋去重，`empty_e1/e2/e3` 未放置），8 条断言：

```
PASS A_CORNER_OUT_OUTSIDE  160/160 points false          # 每栋四角外侧 8 点
PASS B_WING_CORNER_CELLS  121 corner cells (out=117 must be false / in=4 must be true)
PASS C_GAP_CELLS_OUTSIDE  86/86 gap cells                # wings 内 ' ' 格（天井除外）
PASS D_COURTYARD_INSIDE  courtyard center -> own house   # shen_a4/a5 天井中心 (16,18)
PASS E_ROOM_INSIDE  20 room cells -> own house
PASS H_ROOFLESS_OUT  lu_a3(roofless) never triggers
PASS F_FRAMES  frames=5
PASS G_HOUSES  data=22 placed_instances=20 distinct=19 unplaced=empty_e1,empty_e2,empty_e3
INTERIOR_RING_DONE fails=0 checks=8
```

B 的 `in=4` 是 `shen_a4/a5` 的 4 个翼角格 —— 它们确实落在**别的翼的 `.` 室内**上（真在屋里），
所以按分类分两路断言，而不是一刀切要求全 false。

---

## 回归（本轮实跑末行）

```
CAMERA_AXIS_DONE fails=0 checks=8
CAMERA_CHECK_DONE fails=0
RESULT: ALL PASS                      # interior_check
INTERIOR_FRAME_SWITCH_DONE fails=0
INTERIOR_DARK_DONE fails=0            # 窗口模式
INTERIOR_RING_DONE fails=0 checks=8
SCENE_BAKE_CHECK_DONE fails=0 checks=3616
PHASING_CHECK_DONE fails=0 warns=0
SORT_CHECK_DONE fails=0
NPC_CHECK_DONE fails=0
ASSET_DRAW_CHECK_DONE fails=0
ROOFLESS_DONE fails=0 checks=17
YARD_ENTRY_DONE fails=0 checks=61 frames=5 houses=20 gates=32 doors=73
PHASE_MOVE_CHECK_DONE fails=0
DOOR_WALK_DONE fails=0 checks=71 doors=105
HOUSE_ART_CHECK_DONE checks=99 fails=0
FURN_SOLID_DONE fails=0
NICHE_HIDDEN_DONE fails=0 total=21
RESULT checks=32 FAILS=0              # camera_band_check
```

`GREYBOX` 这轮是 `standable=9665 to_a5=8239 blocked_at_step=[145,118,768,395]`，
与基线 `8237 / 397` 差 **2 格 / 2 步**。**不是本次改动造成的**（两次重跑逐位一致，不是抖动）：
`greybox_check.gd` 只 `Timeline.new()` + 读数据，**从不加载 WorldView / CameraRig**，我的两处改动
在它眼里不存在。差异来源是同一工作区里**别的 agent 对 `_ref/houses/houses_data.json` 的并发改动** ——
`shen_a5` 增加了 `doors [[26,24]]` + `gate [[29,33]]`（原先两个都是 `[]`）：多了院门 ⇒ A5 四合院
从南墙（row 33）多开一格入口 ⇒ 可达格 +2、能多走 2 步。`standable=9665` 一位没变就是旁证
（改变的是「能不能走到」，不是「能不能站」）。

---

## 顺带修的一条（白名单外，请复核）

`_mdtest/asset_draw_check.gd` 第 407 行原来是：

```gdscript
wv.player_pos = Vector2(2512, 1104)
_ok(wv._player_inside(HouseShape.house("lu_house"), Vector2(2512, 1104)), "玩家在 lu_house wings 内")
```

`lu_house` 的 hpos 恰好也是 `(2512,1104)`，所以玩家站的是 **wings 矩形的左上角格 `(0,0)`**，
分类 `' '` —— 它能过**只因为旧口径按包围盒算**。改成真·门洞格（院门 `(6,10)`）：

```gdscript
wv.player_pos = Vector2(2720, 1440)   # hpos + (6.5,10.5)×32
_ok(wv._player_inside(...), "玩家在 lu_house 门洞格内")
```

`ASSET_DRAW_CHECK_DONE fails=0`。这文件不在本轮白名单内（且它同时被别人改过瓦片尺寸那段），
改动只有这一处 6 行，请 lead 决定是否保留。

---

## 风险 / 待确认

1. **同工作区并发改动**：本轮期间 `_ref/houses/houses_data.json`（shen_a5 的门/院门）、
   `assets/village/scene/ground_a*_tiles.png`、`scenes/world/world_a5_2026.tscn`、
   `_mdtest/asset_draw_check.gd`、`_mdtest/tile_wire_check.gd` 都被别的 agent 改过。
   任何「数字对不上」的报告都要先排除这一层；greybox 的差异已排除到数据。
2. **天井规则**用「从 lot 边界 BFS 走不进来 ⇒ 天井」。若以后某栋房的院墙开了个口子通到 lot 外，
   这个院子就会被判成户外（与 `shen_a3` 前院同一口径，是**有意的**，但换图时要复查）。
3. **缓存键**沿用 `sealed_cells` 计数。若某栋房的门/院门改动后封墙数不变，且同一 WorldView
   实例跨帧复用，理论上可能拿到旧表 —— 现状数据静态、实例每帧重建，不会触发。
4. `interior_dark_check` 必须窗口模式跑（headless 没有像素），本轮已跑通；CI 里若默认 headless 会假挂。
5. 三张对照图里人物是半透明「虚化」态（进轴镜头下的既有表现，与本次改动无关），
   要看人形请对照 `axis_space.png`。
6. 本轮未动 `docs/HANDOFF.md`（不在白名单）；如需把 0.6s / 新判据写进交接文档，请 lead 分派。