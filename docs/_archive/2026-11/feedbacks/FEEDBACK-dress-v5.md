# dress v5 交付报告：厚边山体（修房屋侵占）+ 边界环闭环 + 边界房

- 基线：`299070e`（dress v4「厚边山体与装饰空房」）
- 本次改动：`data/frames.json`（五帧几何）+ `scenes/world/*.tscn`（重烘产物）
- 世界：150 × 112 格，TILE = 32px（4800 × 3600），`start_pos = (2048, 1864)` = 格 `(64, 58)`

---

## 0. 一句话结论

v4 的山体是「每行按 pos 点避让」长出来的，既盖掉了 `shen_a1` 的整片马蹄印，又在三面边界上留了三道山口 + 两条横带 + 两个一格缝。v5 改成**先由引擎导出禁入图（含房屋真实占地），再用距离场从边界往里长山体**，山体 + 6 间边界房合起来是一圈**连续闭环**，从 `start_pos` 出发 BFS 到不了任何距边界 ≤1 格的格（`BORDER_LEAKS=0`），且新增实心格与五帧任何 `solid_rects` 的相交格数**逐帧为 0**。

---

## 1. 作者三条意见 → 本次处置

### 1.1 「左上角的房屋被山体侵占了」

**根因**：v4 的校验只查了 `data/frames.json` 里 `type:"house"` 条目的 `pos` 一个点，而房屋真实占地是 `pos` + `_ref/houses/houses_data.json` 的 `wings` / `partitions` / `doors` 展开出来的马蹄印，比一个点大得多。`shen_a1` 的 `pos` 像素 `[64, 416]` = 格 `(2, 13)`，v4 西山体 `gx0..9 / gy9..45` 正好整片盖住。

**v5 处置**：不再自己解析 `houses_data.json`（极易算错），改由**引擎自己导出权威实心矩形**：

- `lab/_dump_solids.gd`（本次新增）：`extends SceneTree` → `preload("res://scripts/timeline.gd")` → `tl.load_frames()`，把每帧 `fr.solid_rects`（`FrameData.setup()` 里由 `HouseShape.solid_rects(hdata, hpos)` 展开出的墙格矩形，像素坐标）与 `fr.hotspots` 全量写进 `lab/_solids_<frame>.json`。
- 导出前用 `lab/_strip_dress.py --strip` 把 v4 的 14 个 dress 形状（8 崖 + 6 空房）**文本级 span 删除**，否则导出的禁入图里会包含山体自己 = 循环论证。导出后 `--restore` 从 `lab/_frames_v4_backup.json` 字节级还原（sha256 与备份一致）。
- 实测（不含 dress）：`a1 304 solids / a2 365 / a3 445 / a4 715 / a5 900`，热点 13/14/16/15/11。28px 探针栅格化后每帧实心格 `1484 / 1542 / 1622 / 1896 / 2081`，**五帧并集 = 2542 格**。

### 1.2 封死 v4 遗留的缺口

v4 留在边界上的可站格共 18 个（五帧同一份）：`(62..65, 111)`、`(149, 5)`、`(0, 8)`、`(0/149) × gy46,47,50,51,52,53`。从 `start` 出发 BFS 能走到其中 17 个（另加缓冲格共 34 格距边界 ≤1）。v5 全部封死：

- 西山体从 `gy8` 起就长（`gy0..7` 本来就被河/既有实心占住，不需要加墙）；
- `gy46,47,50..53` 两段横带：**强制 2 格厚**（这两行的 `room=0`，边界格就是路）；
- 南墙把 `gx62..65` 的竖路出口一并盖掉；
- 河岸两个一格缝 `(0,8)` / `(149,5)` 由西山体 `gy8` 起 / 东山体 `gy5` 起覆盖。

### 1.3 空房（作者改判：不散开，并入边界环）

作者否掉了「6 间空房散开」的方案，改为**空房当山体的一段**：每间背面贴山体内缘（不留缝、不留可穿行走道），门朝可玩区，与山体合成一圈连续闭环。数量 4~8 按补环需要定 —— 最终 6 间，东侧 4 间 + 南侧 2 间（西侧没有合适槽位：西侧 `gy90` 以下已被南墙占住，`gy8..56` 的内容离边界太近，见 §6）。

---

## 2. 方法

### 2.1 禁入图 KEEP0

```
KEEP0 = 五帧 solid_rects 并集(probe 28px，2542 格)
      ∪ 道路(road:true 或 label 含「路」，格心口径，1637 格)
      ∪ 热点各点 ±1 格(267)     ∪ data/npc.json 12 站位 ±1 格(90)
      ∪ start_pos (64,58)       ∪ 既有债格(1076)
      = 4299 格
K     = KEEP0 的 8 邻膨胀 1 格（7337 格）—— 「再往里一格就会碰到禁入格或其 1 格缓冲」
```

### 2.2 距离场驱动的内缘（v5 相对 v4 的核心变化）

v4 的厚度只按**本行**算（`t = min(profile, room - BUF)`），完全忽略**相邻行**更近的内容，于是墙在斜对角处贴脸，内缘 279/827 格缓冲 < 4。v5 改成：

```python
content = solids_union ∪ road ∪ hot ∪ npc ∪ {start}
dist    = 8邻 BFS 切比雪夫距离场
depth() : room0 = 本行首个 content 格下标
          room4 = 本行前若干格中 dist >= 4 的格数
          t = min(profile[idx], room4)
          if t < 2: t = min(2, room0)     # 内容离边界 <5 格才被迫贴边封 2 格
```

即：**内缘格到最近可玩内容的 Chebyshev 距离 ≥ 4** 是默认结果，只有「内容本身就在边界 1~3 格内」的行才被迫贴边（§6 逐段列出）。厚度本身仍带确定性抖动（每 5~9 行/列跳 ±2，固定 seed，重跑逐字节一致）。

### 2.3 山体三块（polygon，label `崖`，note 前缀 `v5 `）

| 块 | 格数 | bbox | 厚度 | 顶点 |
|---|---|---|---|---|
| 山体-西 | 732 | `gx0..12  gy8..111` | 0..13 | 112 |
| 山体-东 | 1340 | `gx133..149  gy5..111` | 0..17 | 126 |
| 山体-南 | 2810 | `gx0..149  gy90..111` | 2..22 | 168 |

厚度 0 的行 = 北边界（河/既有实心已封）与东侧顶部 5 行。

### 2.4 边界房六间（rect，label `空房`，带 `facing`）

| # | 侧 | bbox | 格数 | 门朝 |
|---|---|---|---|---|
| 边界房1 | 东 | `gx132..135 gy20..25` | 24 | west |
| 边界房2 | 东 | `gx130..133 gy27..32` | 24 | west |
| 边界房3 | 东 | `gx132..135 gy60..65` | 24 | west |
| 边界房4 | 东 | `gx131..134 gy84..89` | 24 | west |
| 边界房5 | 南 | `gx72..77  gy87..90` | 24 | north |
| 边界房6 | 南 | `gx118..124 gy88..91` | 28 | north |

放置时三条硬断言（不过就退出）：① 房屋格 ∩（KEEP0 ∪ 山体格）= ∅；② **背面外侧一格必须全部落在山体格里**（`BHOUSE_NOT_BACKED`）——这就是「背面贴山、不留缝」；③ 门前一格 ∉ KEEP0（`BHOUSE_FRONT_TIGHT`），门朝可玩区且门前真能站人。

### 2.5 道路截短（为了 V5-2 严格为 0）

山体封口必须压在边界上的路格上（路是真的画到边界外的）。为了不让「新增实心 ∩ 道路」出现非零，把路在三个出口处**截短到山脚**（路是 `solid:false`，不动可站性、不动 MISMATCH）：

| 帧 | 原 | 改 |
|---|---|---|
| a1/a2/a3 | `[0,1472,32,64]`、`[32,1472,32,64]`、`[4736,1472,32,64]`、`[4768,1472,32,64]` | 整块删除（各恰好只覆盖 zone 内 2 格） |
| a4/a5 | `[0,1600,1744,128]` | `[64,1600,1680,128]` |
| a4/a5 | `[2352,1600,2448,128]` | `[2352,1600,2384,128]` |
| a4/a5 | 竖路 polygon 底边 `y=3600` | `y=3520`（路止于 gy109，南山从 gy110 起） |

### 2.6 写回方式：文本级 span 编辑，绝不用 `json.dump`

`lab/_dress_v5_verify.py` 复用 v4 的迷你 JSON 定位器（保留每个节点的字符 span），按 span **逆序**替换每帧 `shapes` 数组的 inner 文本，写盘前自检「重建结果 == 原文」否则 `FORMAT_GUESS_FAIL` 直接退出。`--gen` 幂等：二次运行仍是 `keep=236/238/221/22/22  drop=9  roadpatch=0  add=9`，字节数 `280617` 不变。

---

## 3. 门禁 V5-1 ~ V5-5（`python lab/_dress_v5_verify.py --gen` 原始输出）

```
== V5-1 五帧一致（label:崖/空房，格心口径）==
  V5_1_MISMATCH_DRESS=0  各帧新增格数=[4538, 4538, 4538, 4538, 4538]
  新增实心格合计=4538（崖 4390 + 空房 148）

== V5-2 不压内容（新增实心格 ∩ _dump_solids 禁入图，五帧并集）==
  V5_2_UNION_PROBE=0   V5_2_UNION_CENTER=0
  逐帧 fr.solid_rects（probe 28px / 格心）:
    a1_1926  probe=0  center=0
    a2_1951  probe=0  center=0
    a3_1976  probe=0  center=0
    a4_2001  probe=0  center=0
    a5_2026  probe=0  center=0
  分项: ROAD=0  HOTSPOT±1=0  NPC±1=0  START=0
  违规=0

== V5-3 封口（从 start 出发 BFS，只走五帧都能站的格）==
  start=(64, 58) 可站并集=9720 可达=8653
  BORDER_LEAKS=0  []

== V5-4 压田（允许，≤1500）==
  V5_4_FIELD_OVERLAP=884  FIELD_CELLS=4464
    gy10..19: 52 格 gx134..139
    gy20..29: 16 格 gx132..139
    gy50..59: 23 格 gx2..149
    gy60..69: 263 格 gx2..149
    gy70..79: 260 格 gx2..149
    gy80..89: 270 格 gx2..149

== V5-5 历史遗留债（lab/_dress_verify.py 口径，改前 6510 / 64）==
  MISMATCH=6510  MISMATCH_NO_HOUSE=64  MISMATCH_DRESS=0

== 参考：每帧 28px probe 可站格 ==
  {'a1_1926': 10778, 'a2_1951': 10720, 'a3_1976': 10640, 'a4_2001': 10366, 'a5_2026': 10181}
  五帧都可站=9720  从 start 可达=8653
V5_ALL_OK=True
```

**V5-2 的逐帧相交格数是本报告最该看的一行**：五帧全部 `probe=0 center=0`（两种口径都为 0）。v4 正是漏了这一步才把 `shen_a1` 盖掉。

---

## 4. Godot 侧六项（全部 exit 0）

```
# _mdtest/greybox_check.gd
WORLD=4800x3600
FRAME[0] a1_1926 year=1926 solids=832  hotspots=13
FRAME[1] a2_1951 year=1951 solids=893  hotspots=14
FRAME[2] a3_1976 year=1976 solids=973  hotspots=16
FRAME[3] a4_2001 year=2001 solids=1243 hotspots=15
FRAME[4] a5_2026 year=2026 solids=1428 hotspots=11
REACH_MAP={ "standable": 10472, "to_a5": 8996, "blocked_at_step": [140, 148, 793, 395],
            "band_total": 280, "band_full": 280, "band_ratio": "100%", "ratio": "86%" }
UNEXPLAINED_BLOCKS=0
REACH_OK=true
SPACE_MOVE_DX=40.0
WALL_STOP_Y=880.0

# _mdtest/scene_bake_check.gd（五帧重烘后）
TABLE | a1_1926 | 16950 | 4308 | 415 | 19 | 164 | 296 | S1-S10 OK
TABLE | a2_1951 | 16950 | 4313 | 422 | 19 | 194 | 330 | S1-S10 OK
TABLE | a3_1976 | 16950 | 4452 | 391 | 19 | 281 | 427 | S1-S10 OK
TABLE | a4_2001 | 16950 |  324 | 508 | 23 | 365 | 631 | S1-S10 OK
TABLE | a5_2026 | 16950 |  324 | 508 | 23 | 410 | 823 | S1-S10 OK
SCENE_BAKE_CHECK_DONE fails=0 checks=3140

# phasing_check  PHASING_CHECK_DONE fails=0 warns=0
# sort_check     SORT_CHECK_DONE    fails=0
# npc_check      NPC_CHECK_DONE     fails=0
# hearsay_check  HEARSAY_CHECK_DONE fails=0 warns=0
```

`band_total 288 → 280` **是封口的必要代价，无法避免**：greybox 的 band 采样点只取 `y=1648 / 1680`（`gy51/gy52`）两行 `x=40+32k`，而封死两侧 `gy46..53` 路廊必须在 `gx0..1` 与 `gx148..149` 上放墙，于是每侧各有 2 个采样点被挡（`x=40,72` 与 `x=4744,4776`），共 −8。其余四个关键值（`REACH_OK`、`UNEXPLAINED_BLOCKS`、`SPACE_MOVE_DX`、`WALL_STOP_Y`）逐位不变。

`hearsay_check` 里另有一组写死的旧期望（`standable = 15101`、`to_a5 = 13613`、`blocked_at_step = [145,155,793,395]`），它是用**另一套扫描口径**独立复算的，与 `greybox_check` 的 10205/10472 不同源，本次仍 PASS，不要拿它跟 greybox 的数字对比。

---

## 5. `standable` / `to_a5` 改前改后 + 分解

| 指标 | v4（299070e） | v5 | Δ |
|---|---|---|---|
| `standable` | 10059 | **10472** | **+413** |
| `to_a5` | 8583 | **8996** | **+413** |
| `band_total` | 288 | 280 | −8 |

逐点分解（`lab/_v5_stand_diff.py`，按 `greybox_check.gd:300` 的同一组 15645 个采样点，用 `_dress_verify.is_free` 复算 v4 与 v5）：

```
V4 可站 8583    V5 可站 8996    DELTA=+413
FREED_BY_V5=682（v4 挡、v5 不挡）   NEWLY_BLOCKED_BY_V5=269（v5 新挡）   NET=+413
其中可达域内：FREED=201  BLOCKED=269
残差 = 682 − 269 − 413 = 0
```

**为什么方向是「变多」而不是原作者门禁预设的「变少」**：v4 的山体是 10~16 格厚的实心块，作者 m00180 要求「环内缘离最近可玩内容至少 4 格缓冲」，v5 山体因此整体变薄、把 682 个采样点还给了可玩区；v5 新增的封口墙只吃掉 269 个。两项之差正好等于 +413，**没有第三个来源**，所以变化被完全解释。

---

## 6. 「≥4 格缓冲」的物理下限：149 / 776 内缘格被迫贴边

边界环体检（`--ring`）：

```
环格=4538（山体 4390 + 边界房 148）  内缘格=776
到可玩内容的 Chebyshev 距离 min/中位/max = 1/8/56
分布={1: 54, 2: 72, 3: 23, 4: 131, 5: 26, 6: 26, 7: 49, 8: 20}
缓冲 < 4 的内缘格: 149 / 776
    west   95 格  gy=8-56   gx=0..1
    south  20 格  gy=110-111 gx=59..68
    east   34 格  gy=5-7,43-56 gx=148..149
```

这 149 格**不是风格问题，是几何上无解**：这些位置的可玩内容（`shen_a1` 房屋 lot 在 `gx2`、a4/a5 横路东端到 `gx147`、竖路截到 `gy109` 后正对南山、北端河岸）本身离地图边界只有 1~3 格。要么不封口（`BORDER_LEAKS>0`），要么贴边封 2 格（缓冲 <4）。作者明确「封死」优先，因此选后者，并在此逐段公开。

---

## 7. 出图

- `lab/_shots/v5_a1.png` … `lab/_shots/v5_a5.png`（2488 × 1556，1 格 = 12px），另有带年份的全名 `v5_a1_1926.png` … `v5_a5_2026.png`。
- 分色：山体（橙 + 亮描边）、边界房（蓝 + 亮描边 + 门线）、边界环轮廓（青，闭合）、既有房屋墙格（深棕，**画的是马蹄印不是点**）、农田（土黄）、道路（灰）、河（蓝）、热点（黄圈）、NPC（粉块）、`start_pos`（白十字）。
- 每块新增区域带编号 + 格坐标（如 `山体-西 gx0-12 gy8-111`、`边界房3 gx132-135 gy60-65 门朝内(西)`），右上角图例 11 项（含「边界房：背面贴山、门朝内」「边界环轮廓：闭环（北段靠河/既有实心）」），左下角一行 `可站格 xxxx / 16800（xx.x%）  最大连通区 xxxx 格  BORDER_LEAKS=0`。

---

## 8. 复现

```powershell
$env:APPDATA="$PWD\lab\_userdata"    # 本机 %APPDATA% 对 Godot 只读

# 1) 禁入图（先剥掉 dress 形状，导完还原）
python -X utf8 lab/_strip_dress.py --strip
cmd /c ""D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path . -s res://lab/_dump_solids.gd > lab\_out_dump.txt 2>&1"
python -X utf8 lab/_strip_dress.py --restore

# 2) 生成 + 门禁
python -X utf8 lab/_dress_v5_verify.py --gen

# 3) 重烘五帧 + Godot 门禁
foreach ($id in 'a1_1926','a2_1951','a3_1976','a4_2001','a5_2026') {
  cmd /c ""D:\steam\...\godot.windows.opt.tools.64.exe" --headless --path . -s res://tools/bake_world_scene.gd -- --frame $id > lab\_out_bake_$id.txt 2>&1"
}
foreach ($t in 'greybox_check','scene_bake_check','phasing_check','sort_check','npc_check','hearsay_check') {
  cmd /c ""D:\steam\...\godot.windows.opt.tools.64.exe" --headless --path . -s res://_mdtest/$t.gd > lab\_out_$t.txt 2>&1"
}

# 4) 出图
python -X utf8 lab/_dress_v5_map.py
```

---

## 9. 不足 / 风险（诚实清单）

1. **山体比 v4 薄**：最大厚度 西 13 / 东 17 / 南 22（v4 是 10~16 且分布更单调）。这是「≥4 格缓冲」的直接结果，视觉上边界不再是一条厚重的实心带，而是「薄了一点、但内缘随内容起伏」。
2. **149 / 776 内缘格缓冲 < 4**（§6）。几何上无解，只能二选一；本次选「封口」。
3. **`band_total 288 → 280`**：封两侧 `gy51/52` 路廊的必然代价，已在 §4 说明，不是回归。
4. **边界房是 `rect` 而不是 `house`**：不出马蹄印、不参与房屋朝向/门洞系统，也不能住人（与 v4 空房同性质）。想要真正「能进的房子」需要 `_ref/houses/houses_data.json` 里有一条数据，那是本次禁区。
5. **崖 polygon 与空房 rect 烘焙后是纯色 + `missing` 登记**：`world_scene_spec.gd` 的 `kind_texture("polygon")` 恒 `null`，需要美术在 `asset_draw.gd` / 图集里补贴图才有观感（本次不改美术）。
6. **西侧没有边界房**：`gy90` 以下被南墙占住，`gy8..56` 的内容离边界太近（缓冲不够），塞不下 4 格厚的房子。西侧靠 732 格山体独立封口。
7. **`blocked_at_step` 仍是 `[140,148,793,395]`**：与 v4 相同，说明四步位移探针没被新几何影响，但也说明这套探针的覆盖度有限。
8. 报告里的 `MISMATCH=6510 / MISMATCH_NO_HOUSE=64` 是**既有历史债**（v4 之前就在），本次只是确认「逐位不变」，没有修。