# FEEDBACK · 室内/户外分区（interior-zone）

> 2026-12-01 / 施工 agent：interior-zones
> 任务书：`docs/PROMPT-interior-zone-exec.md`
> 结论：天井鬼畜根因已定位并修掉（跨带翻转 5→0）；连廊/凹廊/天井/院子/操场全部改判户外；操场本就不是实体，只是被家具层挡（正常布景）；用户说的「四合院有房间进不去」实测是 **3 间房完全没门**（不是门位偏），补 3 个门后 18/18 间可达可走；第 5 节回归全绿、数字除「新增 3 个门造成的 2 处采样差」外逐位不变。

---

## 1. 天井鬼畜（跨格 `interior_house` 每帧翻转 → 画面抖动）

### 现象
在有天井的四合院里走动，画面每过一格就切换一次「室内黑幕 ↔ 户外」，屏幕持续闪。

### 证据（改前）

`lab/_yard_probe.gd`（真实位姿 + 真 `refresh_interior()`；摆位方式 `tl.char_pos = p; inst.set("player_pos", p); inst.call("_refresh_all"); wv.call("set_player_state", ...); wv.call("refresh_interior")`）：

```
STATIC shen_a5 天井中心格(16,18) 60帧 changes=0   → 静止不抖（不是时间性 bug）
SWEEP  shen_a5 y=18 x=11..27 steps=64 changes=5
SWEEP  shen_a5 x=18 y=11..25          changes=4
SWEEP  shen_a3 y=17 x=4..24  steps=80 changes=6
```

静止 0 次、一移动就翻 ⇒ 纯位置性判定 bug。

`lab/_zone_dump.gd`（静态比对 `wv._inside_cells_of()` 与 `HS.solid_rects()`）：

```
TOTAL gap=114 flip=212 flip_inner=202
shen_a5 inside=732 gap=32 flip=65 / shen_a4 735·32·65 / shen_a3 379·24·26
```

shen_a5 逐格分类图（`S`=实体墙 `x`=可走但判定户外 `@`=室内）：

```
row14  ooSSSSSSSSS@@@xxxxxxxxx@@@SSSSSSSSoo
row15  ooS@@@@@@@S@@@x@@@@@@@x@@@S@@@@@@Soo
```

### 根因
`shen_a5` 的天井四周有一圈 32 格 `demolished`（拆墙）。`house_shape.grid_of()` 对 demolished 格**仍给 `'#'`**，而 `house_shape.solid_rects()` 会**跳过**它们（所以玩家能站上去）。于是：

- `world_view._build_inside_cells()` 只收 `.`/`D`/`G`，再从地皮边沿 `' '` 做 BFS 收「被墙围死的空地」；
- demolished 格既不是 `.`，也因为 `'#'` 被 BFS 当墙 ⇒ 既不在室内集合也不在天井集合 ⇒ 判 **户外**；
- 天井 x15..21 判室内，两侧 x14 / x22 判户外 ⇒ 沿 y=15..21 横向走一格翻一次。

即：**「可走但字符是 `'#'`」的格 = 判定空洞**。这个空洞不只在 shen_a5，凡有拆墙的房都有（shen_a4 65 / shen_a3 26 / lu_a3 30 / mill_a3 13）。

### 改法
按 lead 定的**原理口径**（不打字符补丁）：*室内 = 玩家能站的格 − 判户外的房间区*。

`scripts/world_view.gd`：

1. 新增 `static func _is_open_room(r: Dictionary) -> bool`：`color_key` 是 `yard`/`field`，或房间名含「廊」即户外。
2. 新增 `var _interior_cells := {}` 与 `func _interior_cells_of(data) -> Dictionary`：以 `_inside_cells_of(data)` 为底，再按 `HouseShape.room_rects()` 把户外房间矩形内的格逐格 `erase`（缓存 key 与旧的同形：`"zone|%s|%d" % [id, sealed_cells.size()]`）。
3. 新增 `func _player_in_room(data, hpos) -> bool`，`refresh_interior()` 改用它。
4. `_build_inside_cells()` / `_player_inside()` **体未改**（它们是「掀不掀屋顶」口径，`_draw_roof`/`_player_in_roof_apron` 和 sort/asset 检查依赖），只补了注释说明两者分工。

这样「站天井里屋顶照旧被掀（不画房顶）」与「不进屋、不黑幕、不夹相机」同时成立。

### 证据（改后）

```
STATIC shen_a5 天井中心(16,18) changes=0 · 拆墙格(14,18) changes=0 · 东连廊(24,18) changes=0
SWEEP  shen_a5 y=18 x=11..27 steps=64 changes=0
SWEEP  shen_a5 x=18 y=11..25          changes=0
SWEEP  shen_a5 y=16 x=12..24          changes=0
SWEEP  shen_a5 x=17 y=12..24          changes=0
SWEEP  shen_a3 y=17 x=6..21           changes=0    （宽扫 x=4..24 仍是 2 次：两端确实进出西/东厢房间）
SWEEP  school  y=23 x=3..34 steps=124 changes=0
```

```
TOTAL_STRICT sflip=125 sflip_inner=115        （改前 flip=212 / flip_inner=202）
shen_a5 732→539 (-193 = 天井49 + 南北连廊各45 + 东西连廊各27)，sflip 65→10
shen_a4 735→542，sflip 65→13
shen_a3 379→313，sflip 26→7
school  912→528 (-384 = 操场360 + 走廊24)，sflip 0→6
```

---

## 2. 连廊 / 凹廊 / 天井 / 院子 / 操场 一律户外

`_interior_cells_of()` 剔除的集合来自 `rooms`：`color_key ∈ {yard, field}` 或名字含「廊」。

实测（`lab/_zone_dump.gd` STRICT 图 + `_mdtest/interior_zone_check.gd`）：

- `shen_a5` 北/南/西/东连廊、天井（中空 9×9）；
- `shen_a3` 西连廊 / 东连廊 / 凹廊·西 / 凹廊·东 / 凹廊·北 / 天井；
- `school` 走廊 + 操场；
- 各栋 `院子`（yard）—— `interior_dark_check` 的 `O3_YARD_NO_DARK` 原本就是绿的，行为一致。

注意：`hall` 这个 color_key **同时**用于堂屋·门厅·起居室和连廊·走廊，所以只能靠名字里的「廊」区分，不能只看 key。

---

## 3. 操场不能是实体、按户外地面画

实测**本来就是**这样，不需要改绘制：

- 实体：`SCHOOL_SOLID (18.5,23.5) solid_free=true`（操场本体无任何 `'#'`）；`(4.0,19.5)` / `(22.0,20.0)` 为 false，那是**家具**升旗台 `[3,19,2,2]` 与主席台 `[21,19,8,2]`，属正常布景。
- 地面：`world_view._ground_spans()` 里 `var is_floor := ch == "." and indoor.has(cell)`，而 `indoor` 只收 `_is_outdoor_key(color_key)` 为假的房间 ⇒ `field` 房间本来就按户外地面画。
- 新增门禁 `Z3_FIELD_NO_SOLID`（360 格操场无实体）、`Z3_FIELD_OUTDOOR`（操场中心判户外）。

---

## 4. 用户实测「四合院有房间进不去」

用**真实移动**验证（新建 `lab/_room_walk.gd`）：`FrameData.CHAR_RADIUS=11` 的 22×22 探针、`tl.solid_free(格心)` 判可站、从院门 `(29,33)` 外的可站格 BFS、沿父链逐格 `tl.move_space()` 真推、落点须与目标格心 <1px。

### 改前

```
WALK_SUMMARY rooms=18 reach=15/18 walk=15/18
BLOCK 东厢·净房    卡在 (29,14) 因墙
BLOCK 东厢·账房    卡在 (29,22) 因墙
BLOCK 倒座·杂物    卡在 (22,26) 因墙
```

### 根因（`_ref/houses/houses_data.json` 的 shen_a5）
`partitions` 里有 `[26,3,26,32]`（东厢整列隔墙 x=26）、`[27,14,32,14]` `[27,18,32,18]` `[27,22,32,22]`（东厢横隔墙）、`[11,26,25,26]`（倒座北墙 y=26）。原 `doors` 9 个中 x=26 只有 `(26,12)`（→耳房·储物）与 `(26,24)`（→倒座·门厅）——
**净房(y15..17)、账房(y19..21)、杂物(x19..25) 三间一个门都没有**，是「门缺失」而不是「门位偏了」。

### 修复（只动 `doors`，符合「确属门位问题才改」）
给 `shen_a5` 追加 3 个门：

| 门格 | 连通 |
|---|---|
| `[26,16]` | 东连廊 ↔ 东厢·净房 |
| `[26,20]` | 东连廊 ↔ 东厢·账房 |
| `[22,26]` | 南连廊 ↔ 倒座·杂物 |

### 改后

```
WALK_SUMMARY rooms=18 reach=18/18 walk=18/18
OK 正房·长辈房/明间·中堂/沈建国书房/耳房·储物/西厢·客房/西厢·灶间/东厢·净房/东厢·账房
OK 倒座·门房/倒座·客房/倒座·杂物/倒座·门厅/门厅·前室/北·南·西·东连廊/天井
```

---

## 5. 门禁

### 新增 `_mdtest/interior_zone_check.gd`（9 条，全 PASS）

```
Z1_ROOM_IN           93 个非户外房间中心格 ∈ 室内集合（每栋非残屋）
Z2_OPEN_ROOM_OUT     20 个户外房间中心判户外
Z2_OPEN_ROOM_RUNTIME 7 个户外格 interior_house=""（shen_a5 天井/连廊、shen_a3 凹廊/连廊、school 操场）
Z3_FIELD_NO_SOLID    360 格操场无实体墙
Z3_FIELD_OUTDOOR     操场中心 (18,23) 判户外
Z4_GAP_CELLS_OUT     拆墙格不再判室内（shen_a5 x14/x22、shen_a3 x9/x18 共 10 格）
Z4_BAND_NO_INNER     shen_a5/shen_a3 户外横穿带内室格 = 0
Z4_SWEEP_NO_FLIP     3 条户外穿行翻转 0 次
Z5_NO_CROSSTALK      19 栋 93 个房心各归其栋
interior_zone ALL PASS  fails=0 checks=9
```

### `_mdtest/interior_ring_check.gd` 的语义翻转（lead 已批准，非放水）

`D_COURTYARD_INSIDE` → `D_COURTYARD_OUTSIDE`：天井格 `(16,18)` 现在应判**户外**。条数不变，仍 `INTERIOR_RING_DONE fails=0 checks=8`（A 160/160、B 121、C 86/86、D PASS、E 20、H PASS、F frames=5、G data=22 placed=20）。

### 第 5 节回归（全量实跑）

| 套件 | 基线 | 本次 | 判定 |
|---|---|---|---|
| scene_bake | 3612/0 | `fails=0 checks=3612` | ✓ |
| interior | ALL PASS | `RESULT: ALL PASS` | ✓ |
| interior_ring | 8/0 | `fails=0 checks=8` | ✓（D 条语义翻转） |
| house_variant | 41/0 | `fails=0 checks=41` | ✓ |
| roofless | 17/0 | `fails=0 checks=17` | ✓ |
| door_walk | 71/113/0 | `checks=71 doors=116 fails=0` | ✓ doors +3 = 我新增的 3 个门 |
| furn_check | 176/0 | `matched=176 mism=0` | ✓ |
| asset_draw | 0 | `fails=0` | ✓ |
| phasing | 0/0 | `fails=0 warns=0` | ✓ |
| sort | 0 | `fails=0` | ✓ |
| npc | 0 | `fails=0` | ✓ |
| yard_entry | — | `fails=0 checks=61` | ✓ |
| interior_frame_switch | — | `fails=0`（F1–F4b ALL PASS） | ✓ |
| greybox | `standable=9665 to_a5=8241 blocked=[145,118,768,393] band 240/240` | `standable=9665 to_a5=8243 blocked=[145,118,768,391] band 240/240 REACH_OK=true UNEXPLAINED_BLOCKS=0` | 见下 |

greybox 的 ±2 **已用 A/B 实测归因**（只回退那 3 个门、其它不动，各跑一次）：

| | `to_a5` | `blocked_at_step` |
|---|---|---|
| 去掉 3 个新门 | `8241` | `[145, 118, 768, 393]` ← 与任务书基线逐位一致 |
| 加回 3 个新门 | `8243` | `[145, 118, 768, 391]` |

即：`shen_a5` 只在 A5 帧落地（`data/frames.json` 里只有 `a5_2026` 有它），`standable` 统计的是 A1 帧 ⇒ 恒 9665；而 `to_a5` 要求「5 帧都可站」，A5 帧上 3 个新门里 2 个扫描采样点从「被墙顶住」变成「可站」（`_scan_reach()` 从 `x=40`/`y=240` 起每 32px 采样，采样点落在格里偏 +8/+16px，3 个门格并不都含采样点）。方向是**变好**（可达格 +2、卡点 -2），`band 240/240`、`REACH_OK=true`、`UNEXPLAINED_BLOCKS=0` 均不变。

---

## 6. 遗留 / 未做

1. **残屋（`lu_a3` sflip=30、`mill_a3` sflip=13）仍会翻**：它们也有 demolished 拆墙格，踩在残垣格上 `interior_house` 仍会在「房间 ↔ 户外」间跳。残屋语义特殊（`lu_a3` `roofless=true`，本就没有屋顶），本次未改；若要彻底消掉，同一套「可走格 − 户外房间区」口径需要再叠一层「残屋不进屋」的开关。
2. **`shen_a4` sflip 仍 13**：shen_a4 是 shen_a5 的旧形态变体，扣掉天井/连廊后残留的翻转来自其自身的拆墙/门厅边界；不在用户报的现象里，未展开排查。
3. **「站在天井里能看见四周屋顶」没做**（任务书明示时间不够，不做）。
4. `lab/_yard_probe.gd` / `_grid_dump.gd` / `_zone_dump.gd` / `_room_walk.gd` 是排查用临时脚本，**未提交**（`lab/` 里还有他人未提交的文件）。
5. 本次改动**没碰** `camera_rig.gd` / `main.gd` / `timeline.gd` / `frame_data.gd` / `player.gd` / `assets/**` / `data/frames.json`。