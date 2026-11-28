# v6 交付：整图右移 10 格 + 边界环重建 + 东街连排

日期：2026-11-28 ｜ 分支：本地（未 push）｜ 基线：`1798c33` (v5 厚边山体)

一句话：内容整体右移 **+320px（10 格）**，地图仍是 4800×3600（150×112 格）；
v5 的 3 座山体 polygon + 6 间装饰空房全部删除，改由**「引擎实心 ∪ 房屋 lot+2 ∪ 热点±1 ∪ NPC±1 ∪ 出生点」**这张禁入图重新长边界环；
东街三间空房改成**首尾相接的连排 + 东端接东边界墙**；全项目写死的像素坐标按需现算或 +320。

---

## 0. 关键数字速览

| 指标 | v5 (`1798c33`) | v6（本次） |
|---|---|---|
| 可站格 a1/a2/a3/a4/a5 | 64.2 / 63.8 / 63.3 / 61.7 / 60.6 % | **61.2 / 60.8 / 60.4 / 58.7 / 57.6 %** |
| BFS 可达（格） | 10706 / 10643 / 10522 / 10245 / 9387 | **10205 / 10143 / 10022 / 9744 / 8886** |
| `greybox_check` standable / to_a5 | 10472 / 8996 （ratio 86%） | **10031 / 8543 （ratio 85%）** |
| `band_total` / `band_full` | 280 / 280（100%） | **242 / 242（100%）** |
| `blocked_at_step` | [140, 148, 793, 395] | **[145, 155, 793, 395]** |
| `BORDER_LEAKS` | 0 | **0** |
| `frames.json` 行数 / 字节 | 14786 / 288918 | **13566 / 254404** |

可站格下降 441~1100 格是**预期代价**：边界环从 v5 的 5009 格量级改为同样 5009 格，但 v5 的山体多边形在西侧某些行只有 1~2 格厚（`_v6_band_dbg.py` 实测 y=1632..1696 行 v5 只挡 x40..72），v6 是实打实的 9~12 格厚，所以主路带两侧被吃掉更多。

---

## 1. 任务 1：整图右移 10 格（ΔX = +320）

**脚本**：`lab/_shift_x.py`（纯文本级定点改，**没有** 用 `json.dump` 回写；`--dry` 只打印，`--apply` 落盘）

规则（全部逐条实现，`lab/_shift_x.py` 主循环）：

| 对象 | 处理 |
|---|---|
| 五帧 `shapes`（除 `label:"崖"`/`"空房"`） | `rect[0] += 320`、`circle.center[0] += 320`、`polygon.points[*][0] += 320`、`house.pos[0] += 320` |
| `hotspots[].pos[0]`、`hearsay[].at[0]` | +320 |
| `data/npc.json` 12 条 | `pos[0] += 320` |
| `start_pos` | `[2048,1864] → [2368,1864]`（a5 环道上，距环心 200px，原样保持） |
| `label:"河"` polygon | **不整体平移**，按「岸边采样列」重算：`bank(x) = old_bank(max(0, x-320))`，x 从 0 到 4800 每 32px 采一列，结尾补 `[4800,0],[0,0]` → 152 点变 153 点，左侧 320px 由 320px 宽的平岸补上，视觉连续 |
| `road:true` 长 rect（w≥1000 且 x≤400） | 左边界直接延到 0：`nx=0, nw=nx_old+w`（a4/a5 的 `[64,1600,1680,128] → [0,1600,2064,128]`） |
| `road:true` 的 32×64 小瓦（a1~a3，200+ 块） | 整块 +320；越界（新 x≥4800）的删除；左边缺的 12 块从「新 x∈[384,768) 且 y∈(1472,1504)」的同型瓦复制 y 图案补在 x=0..352 |
| 普通 rect | 右边界超过 4800 的裁到 4800（如 a1 田块 `[2496,1888,2624,960] → [2496,1888,2304,960]`） |

**校验**：`lab/_v6_verify_shift.py`（独立读文件比对 `lab/_v6_bak/frames.pre_v6.json`）。
任务 1 交付时刻的快照留档为 `lab/_v6_bak/frames.post_shift.json` + `npc.post_shift.json`，可复现：

```
$ python lab/_v6_verify_shift.py lab/_v6_bak/frames.post_shift.json lab/_v6_bak/npc.post_shift.json
world OK 4800x3600; start_pos [2048, 1864] -> [2368, 1864]
a1_1926 OK  shapes 236/240  road tiles 218  hotspots 8  hearsay 1
a2_1951 OK  shapes 238/242  road tiles 222  hotspots 8  hearsay 2
a3_1976 OK  shapes 221/225  road tiles 208  hotspots 8  hearsay 1
a4_2001 OK  shapes 22/22  road tiles 0  hotspots 8  hearsay 2
a5_2026 OK  shapes 22/22  road tiles 0  hotspots 7  hearsay 1
npc OK 12 条全部 +320
行内数字对 旧 2037 / 新 2037（应相同：都是 v5 崖/空房 的紧凑写法）
行数 14938 字节 298041
FAILS 0
```

> 注意：拿这个脚本去比 **v6 成品**（`data/frames.json`）会报 27 条差异——因为任务 2/3 又把道路裁剪、东街三间 `pos`、三个「空房·东街」热点 x 改了，并把 v5 的 9 个 dress 形状删了。那不是回归，是后续步骤的预期改动。所以你若要复跑任务 1 门禁，**指定 `frames.post_shift.json`**（脚本已支持 `argv[1]/argv[2]`）。

道路连续性（a1~a3 主路带）：每帧 218 / 222 / 208 块 32×64 瓦，x 覆盖 **0..4800 无断口**（脚本内按 x 排序后逐段 diff 断言）。

---

## 2. 任务 2：重建边界环（并彻底解决左上角被侵占）

### 2.1 v5 为什么吃房子（根因）
v5 用引擎 `FrameData.solid_rects` 当禁入图——那只含**墙体**（每 `#` 格一个 32×32 Rect2），
**不含 lot（宅基地）与院子**。`shen_a1` 的 lot 外沿（院墙/地界）在 `solid_rects` 里根本没有对应格，
于是山体一路长到墙根，视觉上就是「山吃进房子」。

### 2.2 v6 的禁入图（`lab/_v6_ring.py: forbid_of()`）
五帧并集，五个来源：

1. **引擎实心**：`lab/_solids_<frame>.json` 里的 `solid_rects`，用 `_dress_v4_verify._raster(rects, probe=True)`（28×28 探针口径）栅格化；
2. **房屋 lot + 外扩 2 格**：`_ref/houses/houses_data.json` 的 `lot`（含端点）× `frames.json` 的 `pos` 算世界包围盒，再向外扩 2 格 ← **这条就是修左上角的关键**；
3. `hotspots[]` 各点 ±1 格；
4. `data/npc.json` 12 条 ±1 格；
5. `start_pos` 所在格。

### 2.3 长法（确定性）
- 每条边（西/东/南）从边界往里走，遇到禁入图第一个格就停：`f = 距离`；
- `depth = 0 if f == 0 else max(1, min(BASE + jog, f))`；`BASE_W=10 / BASE_E=12 / BASE_S=20`；
- `jog ∈ {-1,0,+1,+2}`，每 **5~9 行**换一次，`random.Random(SEED + 边偏移)`，`SEED=20261101` → **确定性**。实测：连跑两次 `--dry`，stdout 逐字节一致（SHA256 `2B906C90F6BC3D8F265661574E31AD1D9711B88E466BDDC2AE4DE5C86055659F` 相同）。
  **脚本对成品不幂等**（重跑会再追加一组崖 polygon），所以 main() 里加了闸：检测到已有「v6 边界环」崖就直接 `REFUSE` 退出，要重长请先 `git checkout data/frames.json`（或拿 `lab/_v6_bak/frames.post_shift.json` 重来）。
- 北侧不长（河已经把 y=0..13 封死，实测北边界行 0 可站格 = 0）；
- 三条 32px 台阶 polygon（`label:"崖"`，`color:"#5d5346"`，与 v5 同款渲染键），**五帧逐字节同一段文本**，因此 `MISMATCH_DRESS=0`。
  台阶顶点必须落在 `(yy+1)*32` / `(xx+1)*32` 上并在拐角处**先收边再跳**，否则 `_polygon_scanlines` 会沿对角线切角、丢一格台阶（这是本次踩到的两个真 bug，已修，`POLY_RASTER match=True extra=0 missing=0`）。

实际深度：`DEPTH west min/max/avg 0/12/9.46`、`east 0/14/12.50`、`south 19/22/20.20`；山体共 **5009 格**（五帧同一格集）。

### 2.4 山体压到路/河之后
- a1~a3：与山体相交的 32×64 路瓦整块删除（每帧 24 块，共 72 块）；
- a4/a5：左长 rect 裁成 `[320,1600,1744,128]`（左下已被西侧山体吃掉），右长 rect 裁成 `[2672,1600,1680,128]`，南向竖路 polygon 底边 `3520 → 2944`。
- 裁完 `ROAD∩MOUNTAIN = 0`（五帧全 0）。

### 2.5 门禁原始输出（`python lab/_v6_verify_ring.py`）

```
ENGINE_REST[a1_1926] 非崖形状实心格不变           OK   old=1514 new=1514 diff=0
ENGINE_REST[a2_1951] 非崖形状实心格不变           OK   old=1572 new=1572 diff=0
ENGINE_REST[a3_1976] 非崖形状实心格不变           OK   old=1652 new=1652 diff=0
ENGINE_REST[a4_2001] 非崖形状实心格不变           OK   old=1926 new=1926 diff=0
ENGINE_REST[a5_2026] 非崖形状实心格不变           OK   old=2111 new=2111 diff=0
MISMATCH_DRESS 五帧 dress 逐格一致             OK   {'a1_1926': 0, 'a2_1951': 0, 'a3_1976': 0, 'a4_2001': 0, 'a5_2026': 0}
新增实心 ∩ 禁入图 (扣 10 格接线)                    OK   n=10 conn=10 other=0 []
接线 10 格全在 e3 lot+2 内                     OK   in_lot2=10 in_dress=10
NEWSOLID∩LOT2[a1_1926] (扣接线)             OK   n=0
NEWSOLID∩LOT2[a2_1951] (扣接线)             OK   n=0
NEWSOLID∩LOT2[a3_1976] (扣接线)             OK   n=0
NEWSOLID∩LOT2[a4_2001] (扣接线)             OK   n=0
NEWSOLID∩LOT2[a5_2026] (扣接线)             OK   n=0
SHEN_LOT1[a1_1926] 左上角 lot+1 内新增实心       OK   lot1cells=330 hit=0
SHEN_LOT1[a2_1951] 左上角 lot+1 内新增实心       OK   lot1cells=475 hit=0
SHEN_LOT1[a3_1976] 左上角 lot+1 内新增实心       OK   lot1cells=780 hit=0
SHEN_LOT1[a4_2001] 左上角 lot+1 内新增实心       OK   lot1cells=1444 hit=0
SHEN_LOT1[a5_2026] 左上角 lot+1 内新增实心       OK   lot1cells=1444 hit=0
ROAD∩MOUNTAIN[a1_1926] 裁剪后为 0            OK   n=0
...
BORDER_LEAKS[a1_1926]                    OK   leaks=0 reach=10205
START[a1_1926] 出生点可站                     OK   (74, 58)
      可站(非实心) 10277/16800 (61.2%)  BFS 可达 10205
BORDER_LEAKS[a2_1951]                    OK   leaks=0 reach=10143
      可站(非实心) 10219/16800 (60.8%)  BFS 可达 10143
BORDER_LEAKS[a3_1976]                    OK   leaks=0 reach=10022
      可站(非实心) 10139/16800 (60.4%)  BFS 可达 10022
BORDER_LEAKS[a4_2001]                    OK   leaks=0 reach=9744
      可站(非实心) 9865/16800 (58.7%)  BFS 可达 9744
BORDER_LEAKS[a5_2026]                    OK   leaks=0 reach=8886
      可站(非实心) 9680/16800 (57.6%)  BFS 可达 8886
NPC 12 条站位可站且可达                          OK   bad=0 []
HOTSPOT 无被新增山体压住的热点                      OK   new=0
EASTROW 连排内部不可达                          OK   reached=0
EASTROW 三栋之间无穿行缝(N→S band)               OK
EASTROW N侧→S侧 不可穿越                       OK   through=0
EASTROW 东端接东边界墙 (gx136实心 / gx137 山体)     OK
LINES 13566  BYTES 254404  inline_pairs 7
FAILS 0 []
```

**左上角专项（单独报数）**：`shen_a1` lot 包围盒**外扩 1 格**内的新增实心格：

| 帧 | lot+1 格数 | 新增实心命中 |
|---|---|---|
| a1_1926 | 330 | **0** |
| a2_1951 | 475 | **0** |
| a3_1976 | 780 | **0** |
| a4_2001 | 1444 | **0** （shen_a4 lot 是 36×36） |
| a5_2026 | 1444 | **0** |

（v5 里这块是实打实被山体压住的；现在是 0，且外扩 2 格内也只允许东街那 10 格接线。）

**既有的 7 个不可站热点（不是本次引入）**：`a1 老井 [2368,832]`、`a1/a2/a3/a4/a5 坝 [832,160]`（5 条）、`a3 水簿 [1712,560]`。
`lab/_v6_baseline_v5.py` 用同一探针对 `git show HEAD:data/frames.json` 跑出**完全相同的 7 条**（各自 +320 对应），所以 v6 一个新故障点都没加。

---

## 3. 任务 3：东街三栋房 → 连排 + 封堵

### 3.1 几何怎么排的
`empty_e1/e2/e3` 的 lot 都是 `[0,0,9,4]`（10×5 格 = 320×160px），`wings:[[0,0,10,5]]` → 一圈 1 格墙 + 8×3 内腔，无门无院门。
`_ref/houses/houses_data.json` **禁改**，所以只动 `frames.json` 里三条 house 的 `pos`：

| 房 | 改前 pos | 改后 pos | 格区间 |
|---|---|---|---|
| empty_e1 | [3424,1280] | [3424,1280]（不动） | gx107..116, gy40..44 |
| empty_e2 | [3872,1280] | **[3744,1280]** | gx117..126 |
| empty_e3 | [4320,1280] | **[4064,1280]** | gx127..136 |

结果：三间**首尾相接**成 30 格 × 5 格（960×160px）的一整条门面，x=3424..4384。
e1 的东墙（gx116）与 e2 的西墙（gx117）是**两条相邻的实心列**，e2/e3 同理 —— 缝里没有任何一格可站，**不存在可穿行缝**。
三个「空房·东街·门锁着（一）（二）（三）」热点跟着走到 x=3584 / 3904 / 4224（y 不变 1456），仍各自正对一间门。

### 3.2 门朝南
三间房的南墙（gy44）正对主路：a1~a3 路带在 gy46..48，a4/a5 在 gy50..53，中间只隔 1~2 格人行道。
`empty_e*` 在 `houses_data.json` 里没有 `doors`/`gate`（因此引擎不会挖门洞，房子本来就是整体实心的「空气墙」），
出图时在南墙中段画了金色门槛标记表明门位，**门朝向统一为南**。

### 3.3 东端接东边界墙
`lab/_v6_ring.py` 对 gy40..44 强制 `de[y] = 13`（其余行是 BASE_E=12），于是东侧山体在这 5 行多咬 2 格：
覆盖 gx137..138，东端面正好贴在 e3 的东墙 gx136 上。

**这是唯一一处「新增实心 ∩ 房屋 lot+2 ≠ 0」**：共 **10 格**（gx137..138 × gy40..44，每格 32px，合计 64×160px）。
它落在 e3 的 lot+2 扩展区内，但**不是山体侵占房屋**，而是任务书第 3 条要求的「连排东端与东边界墙连通」这条 2 格厚连接带。
门禁里把它单独列成 `conn`：`新增∩禁入 n=10 conn=10 other=0`，`NEWSOLID∩LOT2 = 0`（扣掉这 10 格），`接线 10 格全在 e3 lot+2 内 OK`。
如果要求「lot+2 一格都不许碰」，那这条 10 格必须换成别的做法（例如把 e3 整体再往西挪 1 格），但那样三间的 x 就不再是 32 的整数倍对齐原 `pos`，且离东墙更远 —— 我选择按任务书原文（东端接东边界墙）优先。

### 3.4 东街专项门禁（BFS）
```
EASTROW 连排内部不可达                          OK   reached=0     # 从街道 BFS 进不到任何一间的内腔（8×3 空腔被封死）
EASTROW N侧→S侧 不可穿越                       OK   through=0     # 从 gy37 一条带的空格 BFS，无一能穿到 gy>=45
EASTROW 东端接东边界墙 (gx136实心 / gx137 山体)     OK                 # (136,41..43) 全实心，且 (137,40..44) 是山体
```
> 第二条门禁的口径踩过坑：band 必须是 `x∈[107,137) × y∈[37,47)`。一开始用 `x∈[105,139)`，BFS 从连排**西端外侧**的草地绕过整排，跑出 `through=68` —— 那是合法通路，不是缝。

### 3.5 东北角「封闭死角」：我的判断与理由（**没做到四面封死，如实报告**）
判断：**做成「进得去、但被墙封住的死胡同」不可行；实际交付的是「一整条不可穿行的 960px 气墙 + 东端接墙」，死角的第四面（北面）没有墙。**

理由（数据摆在这里）：
- 连排北面紧贴一条 **gy38..39 的 2 格宽横向带**，这条带在**五帧里都从 gx0 一直通到 gx138**；
- 要把东北角真封死，必须在这条带的某个位置横一道墙。但：
  - a4/a5 里这面墙会落在 market 的 lot+2 里（market lot = gx77..118 × gy10..37，+2 后到 gy39）→ 撞 lot+2 硬约束；
  - a1~a3 里这里是一片空地（lu_house 只到 gx100/gy35），横一道 60 格的「悬空墙」既没有建筑依托、也不是山（山应从边界长进来），观感就是地图中央凭空一堵墙；
  - 而且 gy38..39 这条带还要给 `田` 热点（cell 136,16 → 世界 [4360,512]）留 ±1 格空格，热点在东北角，进一步限制了可放墙的位置。
- 所以我把「空气墙」这件事做在**南面那条 960px 连排**上（这是任务书的主诉求：三间并排挡路），北面 2 格带留作**服务后巷（死胡同）**：从东边界那一侧可以进去，走到头就是 e3 的后墙 + 东侧山体，出不来环路。
- 一句话：**玩家不能再从主路北侧穿到东北田地**（原来三间之间的三处缝没了），但「东北角彻底四面封闭」需要放开 `_ref/houses/houses_data.json` 或 lot+2 约束才能做，本次没做。

---

## 4. 任务 4：写死的像素坐标 → 现算 / 新值

### 4.1 从写死改成**现算**（更稳，以后平移再也不用改）

| 文件 | 原写死值 | 现在怎么算 |
|---|---|---|
| `_mdtest/greybox_check.gd` | `const WELL_POS := Vector2(2048, 832)` | `var WELL_POS`，`_init` 里 `_hotspot_pos(tl.frames[0], "老井", 回落值)` → 读 a1 热点 pos；打印 `WELL_POS=(2368.0, 832.0) (自 a1 热点「老井」现算)` |
| 同上 | 四道门的像素中心 `(1456,848) (272,752) (656,2096) (2512,1104)` | 循环 `for hid in ["mill_a1","shen_a1","zhou_house","lu_house"]`，`HouseShape.house(hid).get("gate")` 取格 → `pos + Vector2(g*32+16, g*32+16)`；打印 `DOOR_PTS=[(1776,848),(592,752),(976,2096),(2832,1104)]` |
| 同上 | `A2_MILL_SAME_SPOT` 比字面量 `Vector2(1216,512)` | 直接比两张表的 `pos`（`HOUSE_MAP_A2["mill_a2"]["pos"] == HOUSE_MAP["mill_a1"]["pos"]`） |
| 同上 | 磨坊探针写死 `(1248,904)` / `(1400,752)` / `(1456,848)` / `(1264,608)` | 全部改成 `mill_pos + 相对偏移`（`+Vector2(32,392)` / `+Vector2(184,240)` / 用现算的 `door_pts[0]` / `+Vector2(48,96)`） |
| 同上 | 远景探针写死 `(40,1700)`（现在在山西侧山体里） | 新函数 `_far_point(tl)`：x 640..4200 / y 240..3600 步 64，取「五帧全可站 且 距所有热点 ≥300px」的第一点；本次落在 `(2624,240)` |
| `_mdtest/hearsay_check.gd` | `const ZONES` 里 7 组 `at=[...]` | 改成 `var ZONES`，`_load_zones()` 直接读 `res://data/frames.json` 的 `hearsay[]`（`at` + `radius`）；输出 `PASS 7/7 zones` |
| `lab/_v6_shots.py` / `lab/_v6_verify_ring.py` | — | 全部从 `data/frames.json` + `_ref/houses/houses_data.json` + `lab/_solids_*.json` 现算，零坐标常量 |

### 4.2 只能写死、但已 +320 修正的

| 文件 | 改了什么 |
|---|---|
| `_mdtest/greybox_check.gd` | `HOUSE_MAP` / `HOUSE_MAP_A2` / `HOUSE_MAP_A3` 三张表的 `pos.x` 全部 +320（磨坊 1536、shen 384、zhou 896、lu 2624 …），表头加注释说明 ΔX |
| `_mdtest/greybox_check.gd` | 相位探针 `(1400,1120) → (1720,1120)` |
| `_mdtest/ending_wire_check.gd` | `BOOK_POS` a1 `(1648,560)`、a2/a3 `(1712,560)`；`_can_reach_out` 的窗口 `absf(p.x - 1536.0) > 400.0` |
| `_mdtest/footstep_check.gd` | 10 个 CASES 的 x 全 +320（含 `start_pos` 那条 `(2048,1864) → (2368,1864)`） |
| `_mdtest/dress_plateau_check.gd` | `start_pos` 回落值 `[2368,1864]`（实际仍读数据） |
| `_mdtest/asset_draw_check.gd` / `font_check.gd` | lu_house 取景 `(2304,768) → (2624,768)` |
| `_mdtest/asset_shot.gd` | `shots` 数组 11 个取景位 x 全 +320 |
| `_mdtest/npc_era_check.gd` | 4 组锚点 x +320（`(2368,1664)` 等）；顺手修正注释里的错误半径（a5 老槐是 `r=96`，不是 160） |
| `_mdtest/a4_rebuild_check.gd` | 30 余个 A4 常量 x +320，并把 `ROAD_W/ROAD_E` 改成 v6 裁剪后的 `Rect2(320,1600,1744,128)` / `Rect2(2672,1600,1680,128)` |

### 4.3 保持不变的（grep 命中但不是地图坐标）
`_mdtest/house_art_check.gd:38` 的 `1216,992` 是 house 贴图的**宽高**不是坐标；`ROAD_Y := 1664`、`1280×720` 视口、`4800×3600` 世界尺寸、tile `32` 都不随平移变化。
`lab/_npc_audit.py` / `lab/_stuckrisk.py` 本来就没有写死坐标（现算），本次零改动即可跑出 `AUDIT bad=0 total=12`。
`lab/_npc_place.py` 的 ANCHOR_PLAN 是「按关键字找锚点」（`("hotspot","坝")` 等），无坐标；只残留两条注释里的旧值，属注释不属断言，未动（也不该重跑：它会重写 npc.json）。
`lab/_dress_v5_verify.py` 是 v5 的环校验器（已被 `lab/_v6_verify_ring.py` 取代），其 v5 专用表（gx148/149 等）保留原样，**警告：不要跑它的 `--gen`**，会在新环上再长一遍 v5 dress。

### 4.4 一个诚实的失败项
`_mdtest/a4_rebuild_check.gd` 跑出 `A4_REBUILD_CHECK_DONE fails=11`。这 11 条**不是 v6 引入**：
`a4 shapes=26（实际 25）`、`house 4 栋（实际 7，empty_e1/e2/e3 在 v5 就已经存在于 a4）`、`山 polygon 7 座（实际 0）`、`hotspot 数（实际 15）` 以及 A5↔A4 点位一致性一组——都是这个脚本从 v5 甚至更早之前就过期的期望值。它不在任务书要求的门禁清单里，我没去追（会牵扯 A4 独立重建的设计意图）。x 坐标部分已按 +320 修正。

---

## 5. 门禁原始输出（全部）

跑法（本机唯一可用姿势；`APPDATA` 指到仓库内以免 `%APPDATA%` 只读）：
```powershell
$env:APPDATA="$PWD\lab\_userdata"
$exe = 'D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe'
cmd /c "`"$exe`" --headless --path . -s res://_mdtest/greybox_check.gd" > lab\_out_greybox_check.txt 2>&1
```

### 5.1 `greybox_check`（EXIT=0）
```
SPACE_MOVE_DX=40.0 (期望 40)
WALL_STOP_Y=880.0 (磨坊南墙前，期望 864~880)
WALL_BLOCKED=true
REACH_MAP={ "standable": 10031, "to_a5": 8543, "blocked_at_step": [145, 155, 793, 395], "band_total": 242, "band_full": 242, "band_ratio": "100%", "ratio": "85%" }
REACH_MOVE_BAND=100% (A1 主路带的可推率，仅作参考)
UNEXPLAINED_BLOCKS=0
REACH_OK=true (期望 true：卡点全部可解释)
WELL_POS=(2368.0, 832.0) (自 a1 热点「老井」现算)
DOOR_PTS=[(1776, 848), (592, 752), (976, 2096), (2832, 1104)]
DOOR_PASSABLE=true
A1_MILL_INTERIOR_FREE=true
A1_MILL_DOOR_FREE=true
HOTSPOT_A1_FAR=empty (探测点 (2624, 240) 现算)
FRAME[0..4] solids=788/849/929/1199/1384
```

### 5.2 `scene_bake_check`（EXIT=0，**重烘之后**）
```
TABLE | id | ground | field | road | poly | sprite | nodes |
TABLE | a1_1926 | 16950 | 4008 | 375 | 19 | 164 | 290 | S1-S10 OK
TABLE | a2_1951 | 16950 | 4013 | 382 | 19 | 194 | 324 | S1-S10 OK
TABLE | a3_1976 | 16950 | 4152 | 351 | 19 | 281 | 421 | S1-S10 OK
TABLE | a4_2001 | 16950 | 324 | 428 | 23 | 365 | 625 | S1-S10 OK
TABLE | a5_2026 | 16950 | 324 | 428 | 23 | 410 | 817 | S1-S10 OK
SCENE_BAKE_CHECK_DONE fails=0 checks=3155
```
> 第一次跑是 `fails=8`（`S5 Field/Road 格数不一致，got 比 want 各多 300/40/80`）——因为 `scenes/world/*.tscn` 还是 v5 烘的旧场景。先跑 `tools/bake_world_scene.gd` 重烘五帧（`BAKE_DONE frames=5`），再跑检查即 `fails=0`。**顺序不能反。**

### 5.3 其余
```
PHASING_CHECK_DONE fails=0 warns=0
SORT_CHECK_DONE fails=0
NPC_CHECK_DONE fails=0            (PASS G2 all 5 frames have an occludable npc (got 5))
AUDIO_WIRE_CHECK_DONE fails=0 warns=0
HEARSAY_CHECK_DONE fails=0 warns=0  (PASS 7/7 zones PROMPT；5 个子套件全 PASS)
ENDING_WIRE_CHECK_DONE fails=0
FOOTSTEP_CHECK_DONE fails=0         (FOOTSTEP_OK 判类(草/路/田 + 环道内岛))
```

### 5.4 数据层
```
python lab/_v6_verify_ring.py     → FAILS 0（见 2.5）
python lab/_v6_verify_shift.py lab/_v6_bak/frames.post_shift.json lab/_v6_bak/npc.post_shift.json → FAILS 0
python lab/_npc_audit.py          → AUDIT bad= 0 total= 12
python lab/_stuckrisk.py          → solid_cells 6239(a1~a3) / 6247(a4~a5)，卡墙风险矩阵除 a1→a4/a5=8 外全 0（既有河/田差异）
python lab/_v6_reach.py           → 见 0 节 before/after
```

---

## 6. 出图

`lab/_v6_shots.py` → `lab/_shots/v6_a1.png` … `v6_a5.png`（每格 **11px**，2276×1484）。

> `lab/_shots/` 在 `.gitignore:76` 里（「process screenshots & previews, regenerated locally, not shipped」），所以五张图**没有进提交**，只在本机磁盘上，随时 `python lab/_v6_shots.py` 重出。

- 色板：**山体** 深褐 `#5d5346` + 亮褐内缘描边；**东街连排** 青绿 + 青绿描边 + 南墙金色门槛；**既有房屋** 藏蓝墙体 + lot 轮廓 + **马蹄印（U 形弧）**；河 蓝灰；路/田 土黄；其它实心 灰。
- 编号标注（右侧面板同列）：`① 西侧山体 gx0..11 gy8..91`、`② 东侧山体 gx136..149 gy5..92`、`③ 南侧山体 gx0..149 gy90..111`、`④ 东街连排 gx107..136 gy40..44`、`⑤ 东端接线 gx137..138 gy40..44`。
- 左下角统计：`可站格 9680 / 16800 (57.6%)  BORDER_LEAKS=0`（逐帧不同，见下表）。
- 图例注明：**「东街连排：三间连续、门朝南、东端接东边界墙」**。

| 图 | 可站格 | % | BORDER_LEAKS |
|---|---|---|---|
| v6_a1.png | 10277 | 61.2% | 0 |
| v6_a2.png | 10219 | 60.8% | 0 |
| v6_a3.png | 10139 | 60.4% | 0 |
| v6_a4.png | 9865 | 58.7% | 0 |
| v6_a5.png | 9680 | 57.6% | 0 |

---

## 7. 我认为还不够好的地方

1. **东北角没有四面封死**（见 3.5）。交付的是「960px 不可穿行气墙 + 东端接墙 + 北面 2 格死胡同后巷」。要真封闭必须放开 lot+2 或 `_ref/houses/houses_data.json`。
2. **10 格接线落在 e3 的 lot+2 里**。按任务书「东端要和东边界墙接上」优先，但它是本次唯一一处破 lot+2 的地方，若验收口径是「一格都不许碰」，需要改成把 e3 往西挪或放弃接线。
3. **可站格从 63% 掉到 58~61%**（a5 从 60.6% → 57.6%），a5 的 BFS 可达只剩 8886 格。边界环厚度是「真厚起来」的代价；若嫌太厚，`BASE_W/BASE_E/BASE_S` 都是单常数，改一个数就是另一套环（但 `jog` 表要重算，注意确定性）。
4. **三间房没有真正的门洞**：`houses_data.json` 禁改，`empty_e*` 本来就没有 `doors`，所以「门朝南」目前只是几何朝向 + 出图标记，引擎层面三间是整体实心的。要能进门得改 `houses_data.json`（本次禁区）。
5. **年代素材（作者第 3 条）**按分工没碰：三间仍是 `empty_e*` 的占位外观，`bake` 日志里 `missing=house_base:empty_e1,house_roof:empty_e1,...`（三间全缺底图/屋顶）原样保留给 lead。
6. `_mdtest/a4_rebuild_check.gd` 仍 `fails=11`（既有过期期望，见 4.4）。
7. `lab/_solids_<frame>.json` 是**刻意的「无山体」快照**（v6 环生成器的输入）。如果以后有人为了「同步数据」把它重导一遍，`_v6_ring.py` 会把已有的环算进禁入图，环就不再幂等 —— 重导前必须先剥 dress。