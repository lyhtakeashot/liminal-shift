# FEEDBACK — 厚边山体与装饰空房 v4

> 任务：推翻 v3「三座台地 = 一圈 2 格细线」的形态，改成**地图四边的厚实心山体**（边界屏障，玩家走不到也看不到地图外），
> 外加 4~6 间**不可进入的装饰空房**当空气墙。只做几何数据，不碰渲染代码、不碰美术贴图。
> 提交：`feat(map): 厚边山体与装饰空房 v4`

---

## 0. 一句话结论

五帧共用**同一份**新几何（8 块崖多边形 + 6 间空房矩形，逐字节相同），
`MISMATCH_DRESS=0`、新增实心与 热点/NPC/既有房屋/道路 的相交**全为 0**、`MISMATCH_NO_HOUSE=64` 与改前逐位相同；
六个既有 Godot 门禁全绿，新写的引擎口径门禁 `dress_plateau_check.gd` `fails=0`。

---

## 1. 几何清单（五帧逐字节相同，写进每个 frame 的 shapes）

### 1.1 厚边山体（`label:"崖"`，`solid:true`，`points` 多边形，8 块）

| # | 编号 | 格 bbox | 格数 | 点数 | 说明 |
|---|------|---------|------|------|------|
| 1 | 山体-西 | gx0..9 gy9..45 | 106 | 41 | 西沿上半（沈宅/磨坊段，被房屋 lot clamp 到 10 格厚） |
| 2 | 山体-西 | gx0..11 gy48..49 | 14 | 6 | 西沿两段山口之间的岩台（隔开 a1-a3 路与 a4/a5 路） |
| 3 | 山体-西 | gx0..13 gy54..111 | 697 | 69 | 西沿下半（12 格基准 + 锯齿 + 压掉西端田） |
| 4 | 山体-东 | gx134..149 gy6..45 | 595 | 49 | 东沿上半（15 格基准，避开 empty_e3 只差 1 格） |
| 5 | 山体-东 | gx134..149 gy48..49 | 30 | 6 | 东沿岩台 |
| 6 | 山体-东 | gx133..149 gy54..111 | 839 | 69 | 东沿下半 |
| 7 | 山体-南 | gx0..61 gy90..111 | 1259 | 69 | 南沿西段（20 格基准） |
| 8 | 山体-南 | gx66..149 gy90..111 | 1721 | 98 | 南沿东段 |

内缘不规则：`random.Random(20260901)`，每 5~9 格换一次进出，步长 `±1/±2/0`（表见 `lab/_dress_v4_verify.py:_jogs`），
**clamp 规则**：每一行/列的内缘退到「所有帧障碍并集」之外——所以山体会自动绕开沈宅、磨坊、东侧梯田、环岛、竖路，
并形成三处山口。重跑结果完全一致（详见 §5 幂等性）。

**北沿没动**：河道 `gy0..10` 本来就实心，任务书要求不要碰河、也不要在河岸额外加东西，所以北边一格没加。

### 1.2 装饰空房（`label:"空房"`，`solid:true`，6 间）

| # | 编号 | 格 bbox（含端） | 尺寸 | 格数 |
|---|------|-----------------|------|------|
| 1 | 空房1 | gx13..17 gy54..58 | 5×5 | 25 |
| 2 | 空房2 | gx31..36 gy54..58 | 6×5 | 30 |
| 3 | 空房3 | gx40..46 gy54..58 | 7×5 | 35 |
| 4 | 空房4 | gx84..91 gy54..57 | 8×4 | 32 |
| 5 | 空房5 | gx111..118 gy54..58 | 8×5 | 40 |
| 6 | 空房6 | gx122..127 gy54..58 | 6×5 | 30 |

- 都排在 `gy54..58`（主路以南、农田以北那条空带），因为 `gy44..55` 这条带被
  `zhou_house` lot（gx18..29 gy49..55）、a4/a5 环岛（gx56..73 gy44..61）、`zheng_a4` lot（gx76..95 gy58..70）
  和 12 格历史跨帧差异点占满了，硬塞会破坏 V4-2/V4-4。
- 朝向统一 `"facing":"south"`。
- **不进 `hotspots`，没有内部场景**：`type:"rect"`，不是 `type:"house"`（理由见 §6.1）。
- 每间都带 `label:"空房"` + `note:"v4 装饰空房 · 空房N gx… gy…"`，贴图由 lead 按 label 分派。

### 1.3 三处山口（不是漏洞，是 V4-2 的必然结果）

新增实心与道路相交必须为 0，而**路是画到地图边界外的**，所以西/东/南必须让路：

| 位置 | 空出来的行/列 | 为什么 |
|------|---------------|--------|
| 西带 | gy0..8（河与陆）、gy46..47、gy50..53 | a1-a3 主路在 gy46..47 出西边界；a4/a5 主路在 gy50..53 |
| 东带 | gy0..5、gy46..47、gy50..53 | 同上，镜像 |
| 南带 | gx62..65 | a4/a5 的南北向马路一直画到地图南边 gy112 |

西/东 `gy48..49` 留了一块 2 格高的岩台，把两个年代的路面隔开 —— 视觉上山口是「两道岩缝」而不是一个大洞。

---

## 2. 门禁原始输出

### 2.1 `python lab/_dress_v4_verify.py`（本次新写，逐格栅格化 32px，V4-1~V4-4）

```
== V4-1 五帧一致（label:崖/空房 的新增口径）==
  V4_1_MISMATCH_DRESS=0  各帧覆盖格 [4940, 4940, 4940, 4940, 4940]

== V4-2 不压内容（新增实心 ∩ X）==
  V4_2_HOTSPOT=0 []
  V4_2_NPC=0 []
  V4_2_HOUSE=0 []
  V4_2_ROAD=0 []

== V4-3 压田报告 ==
  V4_3_FIELD_OVERLAP=797  (FIELD_CELLS=4464)
    gy10..19: 49 格 gx134..139
    gy20..29:  6 格 gx137..139
    gy50..59: 23 格 gx2..149
    gy60..69: 256 格 gx2..149
    gy70..79: 251 格 gx2..149
    gy80..89: 212 格 gx2..149

== V4-4 历史遗留债（lab/_dress_verify.py 口径）==
  MISMATCH=6510            (改动前就是 6510)
  MISMATCH_NO_HOUSE=64     (改动前就是 64)
  MISMATCH_DRESS=0
  （11 对明细与改前一模一样：a1→a4/a5 各 8 格 (25,54)(50,54)(81,54)(106,54)(25,55)(50,55)(81,55)(106,55)；
    a2/a3/a4/a5→a1 各 4 格 (63,25)(64,25)(63,26)(64,26)）

== 新增与可玩 ==
  新增实心格=4940   五帧可站格 a1=10376

== 山口（路从边界出去的地方，无法封死）==
  西带空行: 0..8, 46..47, 50..53
  东带空行: 0..5, 46..47, 50..53
  南带空列: 62..65

V4_ALL_OK=True
```

压田 797 / 4464 = **17.9%**，全部都压在东端梯田、西端田头、南沿一条边（田是 `solid:false` 装饰，不影响可达）。

### 2.2 `_mdtest/greybox_check.gd`（关键行）

```
FRAME a1_1926 solids=810 hotspots=13
FRAME a2_1951 solids=871 hotspots=14
FRAME a3_1976 solids=951 hotspots=16
FRAME a4_2001 solids=1221 hotspots=15
FRAME a5_2026 solids=1406 hotspots=11
REACH_MAP={ "standable": 10059, "to_a5": 8583, "blocked_at_step": [140,148,793,395],
            "band_total": 288, "band_full": 288, "band_ratio": "100%", "ratio": "85%" }
SPACE_MOVE_DX=40.0  WALL_STOP_Y=880.0  WALL_BLOCKED=true
UNEXPLAINED_BLOCKS=0  REACH_OK=true  TIME_FWD_REACHED=[1,2,3,4]
A1_MILL_INTERIOR_FREE=true  A1_MILL_DOOR_FREE=true  A1_WELL_FREE=false
```

- `solids` 改前是 **536/597/677/947/1132**，改后 **810/871/951/1221/1406** —— **每帧恒定 +274**
  （= 8 个 polygon 的 16px 扫描线 rect 268 条 + 6 个空房 rect），这本身就是「五帧同一份几何」的旁证。
- `hotspots` 13/14/16/15/11 **一个没变**（空房没有生成热点）。
- 任务书给的基线 `solids=238/299/379/649/834`、`hotspots=10/11/13/12/8` 已经过期（工作区里别人先改过 house 墙），
  我以**改动前实跑值** 536/597/677/947/1132 为准做对照。

### 2.3 其余五个门禁

```
_mdtest/scene_bake_check.gd : SCENE_BAKE_CHECK_DONE fails=0 checks=3165
    TABLE | a1_1926 | 16950 | 4308 | 423 | 24 | 164 | 301 | S1-S10 OK
          | a2_1951 | ...   | 4313 | 430 | 194 | 335 | S1-S10 OK
          | a3_1976 | ...   | 4452 | 399 | 281 | 432 | S1-S10 OK
          | a4_2001 | ...   |  324 | 524 | 365 | 636 | S1-S10 OK
          | a5_2026 | ...   |  324 | 524 | 410 | 828 | S1-S10 OK
_mdtest/phasing_check.gd    : PHASING_CHECK_DONE fails=0 warns=0
_mdtest/sort_check.gd       : SORT_CHECK_DONE fails=0
_mdtest/npc_check.gd        : NPC_CHECK_DONE fails=0
_mdtest/hearsay_check.gd    : HEARSAY_CHECK_DONE fails=0 warns=0
    PASS suite npc / sort / asset_draw / phasing / scene_bake   五套全 PASS
```

**重烘**（`tools/bake_world_scene.gd`，五帧逐个跑，产物覆写 `scenes/world/*.tscn`）：

```
FRAME a1_1926 cells ground=16950 field=4308 road=423 | poly=9  sprite=164 nodes=286 | missing=…,polygon:a1_1926,prop_rect:空房:a1_1926
FRAME a2_1951 cells ground=16950 field=4313 road=430 | poly=9  sprite=194 nodes=320 | missing=…,polygon:a2_1951,prop_rect:空房:a2_1951
FRAME a3_1976 cells ground=16950 field=4452 road=399 | poly=9  sprite=281 nodes=417 | missing=…,polygon:a3_1976,prop_rect:空房:a3_1976
FRAME a4_2001 cells ground=16950 field=324  road=524 | poly=13 sprite=365 nodes=617 | missing=well:a4_2001,prop_rect:路标:a4_2001,…,polygon:a4_2001,prop_rect:空房:a4_2001
FRAME a5_2026 cells ground=16950 field=324  road=524 | poly=13 sprite=410 nodes=809 | missing=well:a5_2026,prop_rect:路标:a5_2026,…,polygon:a5_2026,prop_rect:空房:a5_2026
```

missing 里与本次相关的只有两条新 key：`polygon:<fid>`（8 块崖共用，v3 时代就有）
和 `prop_rect:空房:<fid>`（6 间空房，新增，等 lead 接贴图）；`well:`/`prop_rect:路标:`/`empty_e*` 的
`house_base/house_roof` 都是既有历史账，改前改后一样。

### 2.4 `_mdtest/dress_plateau_check.gd`（v3 的台地门禁 → 整体重写成 v4 引擎口径门禁）

判据全部走 `Timeline.is_walkable()`（引擎自己怎么判），不复刻 Python：

```
FRAME a1_1926 index=0 standable=10376
FRAME a2_1951 index=1 standable=10318
FRAME a3_1976 index=2 standable=10238
FRAME a4_2001 index=3 standable=9964
FRAME a5_2026 index=4 standable=9779
V4E1_NEW_SOLID_SHAPES=14  bad=0  []
V4E2_HOTSPOTS=69 NPCS=12  blocked_by_new=0  []
V4E2_LEGACY_BLOCKED=8 (既有实心挡住的，历史账，不判死)
   ["hotspot:老井@a1_1926","hotspot:坝@a1_1926","hotspot:坝@a2_1951","hotspot:坝@a3_1976",
    "hotspot:坝@a4_2001","hotspot:招牌小字@a5_2026","hotspot:账柜@a5_2026","hotspot:坝@a5_2026"]
V4E3_BORDER_CELLS=496  leaks=0  []
V4E3_KNOWN_RIVER_GAPS=2 (河岸缝，五帧都可站) ["[149, 5]", "[0, 8]"]
V4E4_START=[64, 58] reachable_cells=8222
  probe 西田 cell=[14, 70] standable_all5=true reached=true steps=62
  probe 中田 cell=[75, 70] standable_all5=true reached=true steps=65
  probe 东田 cell=[130, 70] standable_all5=true reached=true steps=88
  probe 北村 cell=[40, 30] standable_all5=true reached=true steps=52
  probe 南廊 cell=[64, 100] standable_all5=true reached=true steps=42
DRESS_PLATEAU_OK=true
DRESS_PLATEAU_DONE fails=0 checks=2976
```

- **引擎的 `standable` 与 Python 的 10376 完全对上** —— 两条独立实现互相验证。
- V4E-3 是真正对应用户那句「不让玩家看到山体外部的空白地图」的检查：边界环 496 格（去掉三处山口），
  除下面 §6.3 那 2 格河岸缝外，五帧全部不可站。

---

## 3. 可玩区域、`standable` / `to_a5` 各掉多少、为什么

| 指标 | 改前 | 改后 | Δ | 拆解 |
|------|------|------|----|------|
| `standable`（greybox 采样网格） | 14575 | 10059 | **−4516** | 新挡 4725 − 放开 209 |
| `to_a5`（greybox 采样网格） | 13087 | 8583 | **−4504** | 新挡 4713 − 放开 209 |
| 可站格（a1，32px 格心+28px 探针） | 14958 | 10376 | **−4582** | 4940 新增 − 358（那 358 格原来就被 v3 的崖盖着，拆了又盖回来，净 0） |

- **「放开 209」** = 被删掉的 v3 崖/坡肩/围栏 原本挡住、现在能站的采样点。v3 那批几何五帧是同一份，
  所以两个指标里都恰好是 209（±5 的误差要求下，本次误差 0）。
- **误差核对**：`to_a5` 掉的 4504 = 新增实心 ∩ 原本可达 的 4713 − 放开 209 ⇒ **误差 0 格**（任务书允许 ≤5）。
- **可玩区域还剩多少格**：
  - 单帧（a1）可站格 **10376 / 16800 = 61.8%**；
  - 最大 4 连通可玩区 **10287 格（61.2%）**，包围盒 gx0..149 gy6..111（因为三条山口把边界走廊连进来了）；
  - **五帧都能站** 的格 = **8222**（引擎 BFS 实测，这才是「切帧不会卡住」的有效可玩面积）；
  - 去掉北岸 `gy<11`（河与河岸）后：gx0..149 gy11..111 共 9940 格。
- 为什么掉这么多：四周厚边合计 4748 格崖 + 192 格空房 = 4940 格/帧，占 16800 的 **29.4%**；
  这是「厚到看不见地图外」的必然代价，不是失控。

---

## 4. 出图

`python lab/_dress_v4_map.py`（12px/格 → 2488×1526，字体 `assets/fonts/NotoSansSC-VF.ttf` 20px）：

- `lab/_shots/v4_a1_1926.png`
- `lab/_shots/v4_a2_1951.png`
- `lab/_shots/v4_a3_1976.png`
- `lab/_shots/v4_a4_2001.png`
- `lab/_shots/v4_a5_2026.png`

分色 + 图例：山体（橙/描边）、空房（蓝/描边）、既有房屋墙（深棕）、农田（土黄）、道路（灰）、河（蓝）、
热点（黄圈）、NPC（粉块）、山口（红框）。**14 块新增区域每块都打了编号 + 格坐标**
（`山体-西 gx0-9 gy9-45` … `空房6 gx122-127 gy54-58`），右侧 PANEL 放图例 + 总览
（世界 150×112 / 本帧可站格 10376 / 最大连通区 10287 / 包围盒 / 新增实心 4940 / V4-1~V4-4 数字）。

---

## 5. 数据文件怎么改的（可复核）

- `data/frames.json` **文本级 span 编辑**，不 `json.dump`：自带 mini JSON 定位器保留每个节点的 `start/end`，
  重建每帧 `shapes` 数组的 inner 文本；写盘前先自检「把原元素原样拼回去必须逐字节等于原文」，不等就
  `FORMAT_GUESS_FAIL` 退出不写。删 = `label ∈ {崖,坡肩,围栏,空房}` 或 `note` 以 `v4` 开头（= v3 的 40 条/帧），
  加 = 8 多边形 + 6 矩形（紧凑风格：每个点一行）。
- 每帧 `keep/drop/add = 240/40/14、242/40/14、225/40/14、22/40/14、22/40/14`。
- **语义核对**（`git show HEAD:data/frames.json` 对比工作区，逐形状 md5 指纹）：
  ```
  LABELDIFF '围栏' 75 -> 0     LABELDIFF '坡肩' 30 -> 0
  LABELDIFF '崖'   95 -> 40    LABELDIFF '空房'  0 -> 30
  head_shapes 951  ->  cur_shapes 821
  非 shapes 字段（world/safe_top/safe_bottom/start_frame/start_pos/ground/_note/hotspots/hearsay）逐字段完全相同
  ```
  即：**除了 40 删 14 增，一个字节的语义都没多改**。
- **幂等**：从 `HEAD` 重新落盘两次，产物字节相同（297148 bytes，sha256 `240302fff938…`）。
- `git diff --numstat data/frames.json` = **10131 插入 / 12466 删除**。
  行数差全部来自「v3 的 200 个多边形是按『每个数字一行』写的，v4 的 70 个按『每个点一行』写」，
  不是格式被重排 —— 可用上面的语义核对复核。
  > 注意口径：生成器日志里的 `316293 bytes -> 288458 bytes` 是**字符数**（`len(text)`），
  > 对应的真实字节数是 326613 → 297148（中文 3 字节）。别拿它当 diff 参照。

---

## 6. 我认为还不够好的地方（请 lead 裁）

### 6.1 空房不是 `type:"house"`，是 `type:"rect"` + `label:"空房"`

任务书写的是 `type:"house"`，我没照做，两条硬理由：

1. `scripts/frame_data.gd:44-57` 的 house 分支靠 `HouseShape.house(sid)` 去 `_ref/houses/houses_data.json` 查墙；
   查不到就 `push_warning` + `continue` ⇒ **没有墙、没有碰撞**。而 `_ref/**` 在本次任务里是禁改的。
2. house 即使 `solid:false` 也会自动生成 hotspots（`frame_data.gd` 里 house → hotspots），
   与任务书「它们不进入 hotspots」直接冲突。

所以落地成实心 rect。代价：烘焙时 `tools/world_scene_spec.gd:_bake_rect_prop` 会把它们记进
`missing`（`prop_rect:空房:<fid>`，6 条/帧）并画成纯色块 —— 形状和挡路都是对的，**贴图需要 lead 按 label 接**。
如果一定要 `type:"house"`，得先允许改 `_ref/houses/houses_data.json` 加 6 条 id，并接受它们生成热点。

### 6.2 崖 polygon 在**烘焙路径**上拿不到 cliff 贴图

`Spec.classify()` 对 polygon 只特判 `河/路/岛/山`，`label:"崖"` 落到通用的 `Overlay/polygon`；
而 `kind_texture("polygon")` 恒 `null` ⇒ 烘焙出来的 `scenes/world/*.tscn` 里，8 块山体是
纯色 `#5d5346` + `missing` 记一条 `polygon:<fid>`（8 块共用同一个 key，所以不会刷 8 条）。
这条 missing 在 v3 时代就有（v3 的 崖 也走 polygon），不是本次新增的账。
`scripts/asset_draw.gd:100-105` 的 `POLYGON_TILE_KIND["崖"]="cliff_global"` 只在**运行时绘制**那条路上生效。
要接图，最小改动是在 `tools/world_scene_spec.gd` 给「崖」加一条 → `Overlay/cliff` 映射 + `kind_texture` 返回
`cliff_rock.png`。我**没动** `scripts/**`（禁改）也没动 `tools/**`（任务书没禁但我判断这属于渲染接线，应由 lead 做）。

### 6.3 河岸缝的最角上一格仍可站：`(0,8)` 和 `(149,5)`

边界环 496 格里只有这 2 格（×5 帧 = 10 个判定）还能站。原因很直接：
任务书 §1 要求「北沿不要动河、也不要在河道与陆地交界处额外加（避免把河改丑）」，
而河道在 gx0 只盖到 gy7、在 gx149 只盖到 gy1，东西山体为了不碰河只能从 gy9 / gy6 起，
于是最角上留了 1 格缝。
- 影响：玩家可以沿河岸走到最角上，站在 gx0/gy8 时画面左半边就是地图外。
- 修法（二选一，都要 lead 点头）：① 加 2 个 1 格 `崖` rect（`[0,256,32,32]` 与 `[4768,160,32,32]`），
  不碰河、但会贴着河岸；② 允许山体压到河底一行。
- 我没有擅自加，因为两种都在「不要动河/不要在河岸加东西」这条红线边上。

### 6.4 内缘不规则只有 ±2 格，读起来像「台阶锯齿」而不是山脊

32px 网格 + 只用 polygon 实心几何，能做到的确定性扰动就这个量级。
真要起伏得像山，得靠 `cliff_rock.png` 的贴图轮廓 + 叠几块大小不一的岩块装饰；数据层再加锯齿只会让
V4-2 的避让约束更难满足。

### 6.5 6 间空房排成一条线

`gy54..58` 是唯一同时满足「在主路以南、农田以北」「避开 zhou_house/环岛/zheng_a4/12 格历史差异点」
「五帧都空」的连续空带，所以 6 间落在同一条街上，且 4 间是 5×5~7×5 的近似尺寸。
想散开，要么允许压历史差异点（`MISMATCH_NO_HOUSE` 会变，违反 V4-4），要么允许动 `gy44..55` 里被占的位置。

### 6.6 农田被压 797/4464（17.9%）

东端梯田 gy10..29 被压 55 格、南沿 gy50..89 被压 742 格。田是 `solid:false` 装饰，可达性无影响，
但视觉上东西两端的田被山体吃掉一截。如果美术上不能接受，需要把南带从 20 格收薄（比如 14 格），
可玩区会相应变大。

### 6.7 关于任务书里的两个旧基线

- `solids=238/299/379/649/834`、`hotspots=10/11/13/12/8` 与工作区现状不符（别人先改过 house 墙/热点），
  我用**改动前实跑**的 `536/597/677/947/1132`、`13/14/16/15/11` 做对照，并证明回归后是「每帧 +274、热点不变」。
- `FIELD_CELLS=4464` 是 `_dress_verify.py` 的探针口径；直接数 a1 农田 rect 是 4316 格（11 块）。
  两者不同源，别混用。