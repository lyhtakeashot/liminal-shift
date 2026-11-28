# 反馈 · 边界装饰空房 V9（陆 / 周 / 郑空白复制版）

> 提交：`feat(map): 边界装饰空房（陆/周/郑空白复制版）`
> 基线：`36a4446` → 本次
> 口径：用户 2026-11-28 验收话术 ——「挪到边界 …… 三栋房子都不合格 …… 为什么连房顶都没有了 …… 为什么要保留门的位置 …… 要保证这个房子是这个时代的同时（陆家、周家、郑家的空白复制版），处于地图边缘且不能探索」。

---

## §0 一句话结论

三栋空白复制版**贴着西侧 + 南侧山体内缘**（外墙与崖**零间隙**），**屋顶常驻**（`sealed=true` ⇒ 不再参与娃娃屋剖视），**没有门也没有任何可进路径**（网格 0 个 D/G，室内洪泛可达 0），**五帧同 pos / 同 lot / 同 wings / 同 partitions**（实心格逐帧 `diff=0`），贴图按帧取该帧实有且体量最接近的那一族的 `base+roof`，不新增一张美术。

**与 lead 任务书唯一偏离：没能用「族原 lot 尺寸」（20×13）**——这张地图上**全图 0 个 20×13 空位**（见 §6.1 证明）。改用贴到实际缝隙的 12×7 / 12×7 / 10×6，并把画布宽高比对齐各族贴图（陆 1.43 / 周 1.5 / 郑 1.43），所以贴图**不被拉变形**。

---

## §1 三栋的位置与格坐标

| 位 | 族 | pos(px) | lot | 格范围（含） | lot 格数 | 实心墙格 | 室内格 | 贴哪面崖 |
|---|---|---|---|---|---|---|---|---|
| 位1 | 陆家 | **(288, 1888)** | `[0,0,11,6]` = 12×7 | gx **9..20** / gy **59..65** | 84 | 34 | 50 | 西侧山体：外墙 gx9 紧贴崖 gx8 |
| 位2 | 周家 | **(384, 2176)** | `[0,0,11,6]` = 12×7 | gx **12..23** / gy **68..74** | 84 | 34 | 50 | 西侧山体：外墙 gx12 紧贴崖 gx11 |
| 位3 | 郑家 | **(2464, 2752)** | `[0,0,9,5]` = 10×6 | gx **77..86** / gy **86..91** | 60 | 28 | 32 | 南侧山体：外墙 gy91 紧贴崖 gy92 |

- 三栋间距（切比雪夫，按格）：位1↔位2 = **3 格**（gy66/67 两行空），位1↔位3 = 56 格，位2↔位3 = 53 格（要求 ≥2）。
- 外墙与崖的关系取自**引擎真正用来挡人的 `FrameData.solid_rects`**（不是多边形包围盒）：`lab\_probe_solid.gd` 打印的逐格图上，位1 第 60 行是 `#####..........#`（崖 gx5..8 + 外墙 gx9），位2 第 70 行是 `########..........#`（崖 gx5..11 + 外墙 gx12），位3 第 91 行全空、第 92 行整行是崖 ⇒ **都是零间隙**。

> 过程诚实记录：位3 最初放在 (2464,2688)（底边 gy89），当时用的贴边判定是把多边形**按扫描线跨度整行填满**的近似，它把「崖在别的 x 段扫过去」误判成「这一列也有崖」。换成引擎权威 `solid_rects` 后，南侧崖的顶边其实在 **gy92**，位3 离崖还有 2 格 ⇒ `cliff_adjacent=false`。往下挪 2 格到 (2464,2752) 才是真贴边。同一 bug 也让早先的「并集空白图」在 gx77..86 这一段不可信，本反馈的所有边距结论都以 `solid_rects` 为准。

---

## §2 每帧用哪族贴图

| 帧 | 位1（陆家位） | 位2（周家位） | 位3（郑家位） |
|---|---|---|---|
| a1_1926 | `lu/a1` | `zhou/a1` | `shen/a1` |
| a2_1951 | `lu/a2` | `zhou/a2` | `shen/a2` |
| a3_1976 | `lu/a3` | `zhou/a3` | `shen/a3` |
| a4_2001 | `zheng/a4` ⚠ | `zhou/a4` | `zheng/a4` |
| a5_2026 | `zheng/a4` ⚠ | `zhou/a4` ⚠ | `zheng/a4` ⚠ |

⚠ = 该年代**没有这一族的图**，用「该帧实有、体量最接近」的族顶替（lead 允许的方案），**没有做色调偏移**：
- 位1（陆家）：1976 之后陆家不复存在，a4/a5 用 2001 郑家（同为 20×13 级大户，`zheng_a4`）。
- 位2（周家）：a5 没有周家图（`assets/village/houses/zhou/` 只有 a1..a4），a5 沿用 `zhou_a4`（与 a4 同一张）。
- 位3（郑家）：郑家只在 2001 出现，a1/a2/a3 用该帧的沈家（`shen/a1..a3`），a5 用 `zheng/a4`。

**为什么不按 lead 建议做色调偏移**：`_house_tex(sid)` 只接受 `sid → (族, 帧)`，色调是 `_draw_house_base` / `_draw_roof` 的 `tc`（全局时代色）统一给的。要单独给三栋偏移，得在绘制链路里加「按 id 改色」的特例——那是给别人的渲染代码开洞，且会让三栋在切帧时颜色跳变。选**不做特例**，把年代缺口如实写在这里。

---

## §3 无门 / 不可探索，怎么做到的

1. `_ref/houses/houses_data.json` 里 15 条 `bnd_*`：`doors: []`、`gate: []`、`rooms: []`、`furniture: []`、`clue: ""` ⇒ 网格里 **0 个 `D`、0 个 `G`**，`HouseShape.door_rects()` 返回空 ⇒ `FrameData.setup()` 不会产生任何入口判定；`hotspots()` 只认 `clue:true` 的家具 ⇒ **0 个热点**。
2. **封死对角缺口**：`grid_of` 的墙环判定是「非室内 且 四邻有一个室内」，所以 lot 四角天然不算墙，会留 4 个斜穿缺口。`wings = [[0,0,lot_w,lot_h]]`（整 lot 一格室内）+ 四角 `partitions`（位1/位2：`[0,0,0,0] [11,0,11,0] [0,6,0,6] [11,6,11,6]`；位3：`[0,0,0,0] [9,0,9,0] [0,5,0,5] [9,5,9,5]`）把角补齐 ⇒ 墙环闭合。
3. **屋顶常驻**：`scripts/world_view.gd` `_draw_roof` 原逻辑是「玩家站在室内 / 站在北侧 96px 屋檐余量里 ⇒ 整块屋顶不画」。这正是用户说的「为什么连房顶都没有了」——从北边走过去，房子只剩一个没有顶的空壳。现在包一层 `if not bool(data.get("sealed", false))`，**`sealed=true` 的装饰房永远画屋顶**，剖视只对可进入的家族正房生效。
4. 实测：室内格洪泛可达 = **0 / 0 / 0**（`_mdtest/boundary_house_v9_check.gd` B4）；玩家从东侧按 `move_left` 顶墙，停在 **x=689.3**（墙东沿 672 + 角色半径 14 左右），`dx=46.7` 后不再前进。

---

## §4 改动清单

| 文件 | 改了什么 |
|---|---|
| `_ref/houses/houses_data.json` | 重写 15 条 `bnd_a1..bnd_c5`：lot/wings/四角 partitions/doors/gate/rooms/furniture/clue/`sealed:true`/name/story/note（旧 V8 里提到「3968,1216 / 玩具店贴图」的过期文案已全部替换） |
| `scripts/world_view.gd` | ①`const FAMILY` 的 15 行 `bnd_*` 指向 §2 的表；②`_draw_roof` 的早退包 `sealed` 判断 |
| `data/frames.json` | 每帧末尾追加 3 个 `{"type":"house","id":"bnd_xN","pos":[...],"solid":true,"note":"v9 边界装饰空屋·无门·不可进入"}`；形状数 224/226/209/30/30 → **227/229/212/33/33**（每帧 +3，逐条对应上表三个房位） |
| `lab/_bh_write.py` / `lab/_bh_verify.py` / `lab/_probe_solid.gd` / `lab/_probe_free.gd` / `lab/_bh_shot.gd` / `lab/_bh_cmp_shot.gd` | 写入器 / 逐格校验 / 权威实心图 / 可站点导出 / 截图（均在 `lab/`，未提交） |
| `_mdtest/boundary_house_v9_check.gd` | 本项目门禁 B1–B6（引擎侧，读真实 `frame_data`） |

---

## §5 门禁原始输出

### 5.1 引擎侧 `_mdtest/boundary_house_v9_check.gd`（`BND9_OK=true`, `BND9_FAILS=0`）

```
B1_POS_IDENTICAL=true
B2 位0 (bnd_a1) solid=34 五帧diff=0
B2 位1 (bnd_b1) solid=34 五帧diff=0
B2 位2 (bnd_c1) solid=28 五帧diff=0
B3_DOOR_RECTS=0 (期望 0)
B3_HOTSPOTS=0 (期望 0)
B4 位0 室内空格=50 洪泛可达=0 (期望 0)
B4 位1 室内空格=50 洪泛可达=0 (期望 0)
B4 位2 室内空格=32 洪泛可达=0 (期望 0)
B5 位0 pos=(288.0, 1888.0) lot格=84
   a1_1926 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a2_1951 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a3_1976 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a4_2001 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a5_2026 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
B5 位1 pos=(384.0, 2176.0) lot格=84
   a1_1926 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a2_1951 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a3_1976 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a4_2001 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a5_2026 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
B5 位2 pos=(2464.0, 2752.0) lot格=60
   a1_1926 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a2_1951 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a3_1976 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a4_2001 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
   a5_2026 house_lot_plus2=0 road=0 cliff=0 cliff_adjacent=true
B6_START=(2368.0, 1864.0) (起点 (4800.0, 3600.0))
BND9_FAILS=0
BND9_OK=true
```

### 5.2 逐格 python 校验 `lab/_bh_verify.py --plan`（全 PASS）

```
   PASS 五帧均不撞 cliff / 水 / 路 / 热点 / NPC / 起点 / other（各 0 格）
   PASS a1..a5 撞既有 house lot+2：0 格
   PASS a1..a5 与崖最近距离=1 格（1=外墙紧贴山体）
   位1 陆家 ↔ 位2 周家 最小切比雪夫间距=3 格
   位1 陆家 ↔ 位3 郑家 最小切比雪夫间距=56 格
   位2 周家 ↔ 位3 郑家 最小切比雪夫间距=53 格
   实心格集合（逐帧）houses_solid = 244 / 276 / 330 / 475 / 572
       其中 bnd_a=34 bnd_b=34 bnd_c=28（五帧完全一致）
   新三栋实心格五帧一致性：15 行全 diff=0 PASS
```

### 5.3 五帧实心格一致性

- 新三栋各自的实心格集合五帧 `diff=0`（上表 15 行）。
- **全图 `type:"house"` 的实心格集合五帧不可能一致**——这张地图本身就是「五帧不同房子」：a1/a2/a3 有磨坊/沈/周/陆共 4 栋，a4 换成市集/沈/周/郑，a5 换成市集/沈/玩具店/学校。所以任务书里「五帧 house 实心格集合 diff=0」只能落在**新增的三栋**上，这一点在 §5.2 已逐格给出。

### 5.4 六套回归（全绿）

| 套件 | 输出 |
|---|---|
| `greybox_check` | `WORLD_OK=true START_OK=true HOTSPOTS_OK=true TIME_FWD_REACHED=[1,2,3,4]` `REACH_OK=true`（`band_ratio=100%`） |
| `scene_bake_check` | `SCENE_BAKE_CHECK_DONE fails=0 checks=3130` |
| `phasing_check` | `PHASING_CHECK_DONE fails=0 warns=0`（`PAIR_A4_A5_NEAR0=true`） |
| `npc_check` | `NPC_CHECK_DONE fails=0` |
| `hearsay_check` | `HEARSAY_CHECK_DONE fails=0 warns=0`（内含 npc/sort/asset_draw/phasing/scene_bake + `greybox REACH_OK=true` 全 PASS） |
| `sort_check` | `SORT_CHECK_DONE fails=0` |
| 附加：`house_art_check` | `checks=99 fails=0` |
| 附加：`interior_check` | `RESULT: ALL PASS`（62 墙格 / 43 室内格） |
| 附加：`evidence_archive_check` / `diary_check` | `fails=0` / `fails=0` |

### 5.5 `standable` / `to_a5` 改前改后（逐点解释）

| 指标 | 改前（HEAD 数据） | 改后 | 差 |
|---|---|---|---|
| `standable`（A1 可站扫描点） | **10085** | **9969** | **−116** |
| `to_a5`（五帧都能站） | **8597** | **8481** | **−116** |
| `blocked_at_step`（a1→a2/a3/a4/a5） | `[145, 155, 793, 395]` | `[145, 155, 793, 395]` | **不变** |
| `band_full / band_total` | 240 / 240 | 240 / 240 | 不变（主路带没被碰） |

`−116` 不是估算，是**逐点集合差**（`lab/_probe_free.gd` 在 greybox 同一条扫描网格上导出可站点集，改前/改后各导一次，python 做差）：

```
before 10085 after 9969 lost 116 gained 0
位1 陆家  lost=39  （lot 内 32 + lot 外扩 1 格 7）
位2 周家  lost=39  （lot 内 32 + lot 外扩 1 格 7）
位3 郑家  lost=38  （lot 内 32 + lot 外扩 1 格 6）
lost outside all lots(+1) = 0
```

- **lot 内 96 点**：新墙格 + 被围死的室内（墙 34+34+28=96 格实心；室内 50+50+32 原本可站，现在进不去也不可站）。
- **lot 外扩 1 格 20 点**：`is_free()` 用 28×28 的探针方框判人，紧贴墙外侧 14px 的点也会被判不可站 —— 这是「站在墙根」的正常表现，不是新占格。
- 增量正好等于 `to_a5` 的 −116：这 116 点在改前**五帧都空**（田/空地），改后五帧都被同一堵墙占住，所以 `to_a5` 同步掉同样的数。
- `blocked_at_step` 四步一个都没动 ⇒ 没有任何一格因为新房子变成「切帧被顶住」。

---

## §6 为什么没用「族原 lot 尺寸」

### 6.1 全覆盖搜索的结论：0 个 20×13 空位

在**五帧并集**的占用图（崖 + 河 + 路 + 既有房子 lot + 热点 + NPC + 起点，全部算硬占用；田算软占用也给出结果）上滑窗搜索：

```
== lu/zheng 20 x 13 free rects: 0      （allow 田 = True 也是 0）
== zhou 12 x 7 free rects: 18 —— 全部落在东侧崖边，最佳 gx124/gy22（旧 V8 那个位置）
最小 hard 冲突的 20x13 位置仍压 8+ 格
```

地图被占满的原因不在「山体」，而在 **2001/2026 的大体量建筑 lot**：市集 42×28 格（gx77..118 / gy10..37）、沈家 a4/a5 36×36 格（gx12..47 / gy13..48）、学校 38×30（gx28..64 / gy60..88）、玩具店 gx78..98 / gy62..81、郑家 a4 gx86..105 / gy58..69。**再叠加 lot+2 的净空**，西南两块稻田带只剩 12~13 格宽的窄条。

⇒ 要用族原尺寸，只能回到东侧崖（旧 V8 的位置，用户已经否掉「不在边界山体、且离街太近」）。这里选择**缩到缝隙、保贴图比例**，并把证明留档。

### 6.2 三栋正好落在稻田地（gy59..88）里，要不要担心？

不担心，理由：
- a1/a2/a3 的田是**无标签矩形**（`shapes` 第 198–208 条），`solid=false`，只画地面纹理；房子在 `shapes` 里排在它们**之后**（第 209 条起），`_draw_back` 按列表顺序画 ⇒ 房屋 base 完整盖住田格。
- a4/a5 **没有田**（2001/2026 的田已经没了），而那两帧的学校 (896,1920)、玩具店 (2496,1984) 本来就摆在这条带上 —— 先例一致。

---

## §7 截图（都在 `lab/_shots/`，未提交）

| 文件 | 内容 |
|---|---|
| `bh9_far_west_a1.png` | 1926 帧、西侧：位1（陆家）+ 位2（周家）两栋贴着左侧山体，屋顶完整 |
| `bh9_far_south_a1.png` | 1926 帧、南侧：位3 贴着南侧崖顶，下方即崖 |
| `bh9_close_a1.png` | 位1 近景（站在东墙外）：可见屋顶瓦垄 + 南立面，**没有可走的门洞** |
| `bh9_blocked_a1.png` | 按住 `move_left` 走到底：`BLOCK_START=(736,1984) BLOCK_END=(689.3,1984)`，停在墙东沿 672 外 |
| `bh9_far_south_a5.png` | 2026 帧同位3：换成郑家贴图（年代替代） |
| `bh9_cmp_lu_real_a1.png` | 对照：真·陆家正房（玩家在屋内 ⇒ 娃娃屋剖视，看得见家具） |
| `bh9_cmp_lu_bnd_a1.png` | 对照：边界陆家复制版（玩家在屋外 ⇒ 屋顶常驻），同一套 base+roof |
| `bh9_cmp_zhou_real_a1.png` | 对照：真·周家（12×7 原尺寸） |

---

## §8 我自己认为最丑的三处

1. **屋顶只盖住 lot 的 ~75%，右边剩下一条平涂的「院子」**。这不是我贴图贴歪：`lu/a1_roof.png`、`zhou/a1_roof.png`、`shen/a1_roof.png` 的**不透明区本身就只占画布 67%~75%**（原画是「正房 + 院子」，院子部分在 roof 图里是透明的，露出 base 图的夯土院子）。原尺寸的正房也是这样，但**尺寸缩到 12×7 后院子那一块几乎没有细节，读起来就像「屋顶缺了一条」**。最像的是位3（10×6，沈家红瓦只占 3/4）。
2. **南立面那条「墙裙」在缩小的 lot 上比例失真**。base 图的 `EXTRUDE=32px` 南立面是**固定高度**，房子横向被压小之后，这条墙裙相对显得又高又平，看着像贴了一条灰白胶带。位1/位2 都是这个观感。
3. **`cliff_adjacent` 的判定我改过两版，这个门禁本身不硬**。第一版直接读多边形做点包含，位3 假贴边（`false` 但当时没察觉）；第二版用「格矩形 vs 多边形相交」，位1/位2 变 `true` 但位3 仍 `false`；最后是靠 `FrameData.solid_rects`（引擎真正挡人的那份）逐格打印才定下来。如果以后有人把山体多边形换成矩形、或改扫描线，这个判定和实心图可能再次对不上——**建议把「贴边」定义成「外墙格与 `solid_rects` 里的崖格 4 邻相接」，写进 `_mdtest` 当硬门禁**，我现在只在 V9 自检里做了一次性验证。

另外两个诚实话：
- 贴图 base 里画着**门和院门**（家族原画就有）。数据侧 0 个 D/G、墙环闭合、玩家走不进去，但**视觉上能看见一扇画出来的门**。要彻底没有门的观感，只能另造一张无门的美术 —— 那违反「不新增美术」。
- 位1/位2 占了 gy59..74 的稻田窄条，**在 a1/a2/a3 里它们站在田上**；这不是 bug（田是软地面、房子后画），但如果美术后面想给稻田加「田埂」细节，这两栋的位置要重新挑。