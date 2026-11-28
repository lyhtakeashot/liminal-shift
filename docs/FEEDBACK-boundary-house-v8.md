# V8 边界装饰房（陆 / 周 / 郑 空白复制版）· 交付反馈

- 分支：本地 commit `feat(map): 边界装饰房(陆/周/郑 空白复制版)(V8)`（未 push、未打包）
- 基线：v8 之前的 HEAD = `24915d1`（v7 三个院子 = `4a7bf31`）
- 一句结论：**v7 在东街内部建的三个院子（8 面院墙 + 3 个院门 + 3 条热点）已整批撤净；东崖内侧立起三栋「有屋顶、无门、不可探索、五帧同一位置」的空屋，外观逐帧取该年代的实有建筑（不跨年代借图）。** 七套门禁全绿，`fails=0`。

---

## §1 三栋坐标与 lot（五帧完全相同）

三块位都在**东崖内侧同一条走廊**上（世界 4800x3600 = 150x112 格，32px/格；东崖内缘 x=136 格 = 4352px，锯齿处到 139 格）。lot 东边 x=135 格，即**贴着崖内缘只隔 1 格**。

| 位 | sid（逐帧不同） | pos（px） | 格 cell | lot（格） | lot_rect | 到崖内缘 |
|---|---|---|---|---|---|---|
| A（北） | `bnd_a1` … `bnd_a5` | `(3968, 704)` | (124, 22) | `[0,0,11,6]` | `P(3968,704) S(384,224)` | 东 1 格 |
| B（中） | `bnd_b1` … `bnd_b5` | `(3968, 960)` | (124, 30) | `[0,0,11,6]` | `P(3968,960) S(384,224)` | 东 1 格 |
| C（南） | `bnd_c1` … `bnd_c5` | `(3968, 1216)` | (124, 38) | `[0,0,11,6]` | `P(3968,1216) S(384,224)` | 东 1 格 |

- 三块位各 12x7 格（384x224px），纵向排列，A 占 y22..28、B y30..36、C y38..44，**位与位之间空 1 行**（y29 / y37）。
- 为什么只有东边：全图逐格扫过（`lab/_v8_site.py` / `lab/_v8_zoom.py`），原生 20x13 的房屋在整张图上**候选 0**；西/北/南三边崖带外的空地全部太窄（北岸 4 行、西侧最宽 11 行、南侧 1~3 行），只有东崖内侧这条 x121..135 的竖带同时满足「够宽 + 不压任何房屋 lot+2 / 田 / 路 / 热点 / NPC / 出生点」。地图内部（东街那边）刻意一寸没占。

### 为什么是「三个位 × 五个 sid」而不是三个 sid

`scripts/world_view.gd:820` 的 `const FAMILY` 是 **sid → (族, 帧)** 全局表，`_house_tex(sid)` 只按这张表取 `assets/village/houses/<族>/<帧>_base.png` / `_roof.png`，**拿不到当前时间轴帧**。要让同一个位上「1926 是周家、2001 是郑家」，只能一位一帧一个 sid。于是 15 个 sid：`bnd_a1..a5 / bnd_b1..b5 / bnd_c1..c5`，全部登记进 FAMILY（15 行），`_house_tex` 一行没改。`houses_data.json` 也相应加 15 条记录（不是 3 条）——这是这张全局表逼出来的，不是设计偏好。

---

## §2 五帧 × 三位 用哪栋房子（逐帧取该年代实有建筑，不借图）

按 lead 2026-11-28 的口径：**每个位在每一帧都用该帧真实存在的一栋房子做外观**，绝不出现「这个年代还没有的房子」。

| 帧 | 位A（北） | 位B（中） | 位C（南） |
|---|---|---|---|
| 1926 `a1_1926` | `zhou_house`（周家） | `lu_house`（陆家） | `shen_a1`（沈家） |
| 1951 `a2_1951` | `zhou_a2`（周家） | `lu_a2`（陆家） | `shen_a2`（沈家） |
| 1976 `a3_1976` | `zhou_a3`（周家） | `lu_a3`（陆家） | `shen_a3`（沈家） |
| 2001 `a4_2001` | `zheng_a4`（郑家，浅灰砖二层楼） | `zhou_a4`（周家大宅） | `market`（集市场） |
| 2026 `a5_2026` | `market`（集市场） | `school`（学校） | `toyshop`（玩具铺） |

- 选取顺序：先筛「该帧真实存在」，再在剩下的里挑 **画布宽高比最接近 12x8=1.5** 的（拉伸变形最小），同时尽量让三个位不重复。
- 陆家只到 1976、郑家只在 2001 —— 所以 2001/2026 的位A/位B 换成了该年代的本土公共建筑（集市场 / 学校 / 玩具铺），**没有把陆家或郑家搬到它们不存在的年代**。
- 贴图核对（B4）：15 个 sid 的 `_base.png` 与 `_roof.png` **全部存在、尺寸一致**（缺 roof 是 v7 画纯色块的直接原因）。

---

## §3 墙线（wings）定稿：既要没纯色板，又要不破坏 phasing

### 踩到的两个坑

1. **wings 取整块 lot ⇒ 纯色板**。`_draw_roof` 先按 wings 逐翼 `draw_rect` 铺纯色屋顶（`scripts/world_view.gd:1140-1152`），**之后**才把屋顶图贴上去（`:1161-1163`）。美术建筑只占画布一部分（周家建筑 8x6 / 画布 12x8），wings 取 12x7 时纯色矩形从建筑外侧溢出到院子，屋顶图在那里是透明的 ⇒ 露出纯棕色板。**这正是用户这次否掉的「纯色块」**（第一版实机截图已复现）。
2. **wings 逐帧贴合各自美术 ⇒ phasing 红**。按源建筑占位等比缩到 12x8 后，`PAIR_3_4_BLOCKED=333`（容差 320、v8 前基线 295）。phasing 只数「a4 可站 ∧ a5 实体」的格，墙环逐帧变形必然贡献翻面。

### 定稿规则

> **同一个位的 a4/a5 两帧共用同一套墙线**，取「两代美术建筑占位」的交集：
> 交集 ⊆ 两代美术建筑 ⇒ 纯色矩形一定压在屋顶图底下（不出板）；两帧墙线完全相同 ⇒ 翻面 0 格、phasing 回到基线。

| sid | 用哪栋房子 | wings | 说明 |
|---|---|---|---|
| `bnd_a1/a2/a3` | 周家 1926/1951/1976 | `[[0,0,8,6]]` | 周家美术建筑占位 8x6 |
| `bnd_a4` | 郑家 2001 | `[[0,0,9,6]]` | 郑家美术建筑占位就是 9x6 |
| `bnd_a5` | 集市场 2026 | `[[0,0,9,6]]` | 集市场铺满画布，但与 a4 共用 9x6 |
| `bnd_b1/b2/b3` | 陆家 1926/1951/1976 | `[[0,0,9,6]]` | 陆家美术建筑占位 9x6 |
| `bnd_b4` | 周家大宅 2001 | `[[0,0,10,7]]` | 周家大宅占位 10x7 |
| `bnd_b5` | 学校 2026 | `[[0,0,10,7]]` | 学校铺满画布，但与 b4 共用 10x7 |
| `bnd_c1` | 沈家 1926 | `[[0,0,9,6]]` | 沈家 a1 占位 9x6 |
| `bnd_c2` | 沈家 1951 | `[[0,0,12,5]]` | 沈家 a2 两翼，另一翼缩放后退化、不产生室内 |
| `bnd_c3` | 沈家 1976 | `[[0,0,12,4]]` | 沈家 a3 三翼，取北侧主体翼 |
| `bnd_c4` | 集市场 2001 | `[[0,2,12,5]]` | 与 c5 共用 |
| `bnd_c5` | 玩具铺 2026 | `[[0,2,12,5]]` | 玩具铺美术建筑占位就是 [0,2,12,5] |

**沈家 a4/a5 特意没用**：六翼等比缩到 12x8 后退化成 `[[1,0,11,3],[1,5,11,2],[1,0,3,7],[8,0,3,7],[3,2,2,4],[7,2,2,4]]`，其中高 2 格的翼内缩后**没有室内格**，中部天井 x4..7,y3..5 与 lot 南边连通 ⇒ 玩家能走进被屋顶盖着的天井里，违背「不可探索」。（网格打印在 `lab/_v8_flip_out.txt`。）

**墙线比美术建筑小的代价**：a5 集市场 / b5 学校 / c4 集市场 的墙线比美术建筑小一圈，那圈（东侧 2~3 列 / 北侧 2 行）是「屋顶图铺得到、但没有墙」的带子 —— 玩家可以走进去，被屋顶盖着。c4 的北侧 2 行在实际观感上是好的（在屋顶让开区里，见 §6-②）；a5 / b5 的东侧带子贴崖，玩家基本不会去，**但这是可见的妥协，请 lead 确认能否接受**。

---

## §4 B1–B8 结果（原始输出摘录，全文见 `lab/_out_bnd.txt`）

### B1 三个位：lot/pos 五帧一致 + 都是实心房子 —— 全 OK

```
位a lot_rect=[P: (3968.0, 704.0), S: (384.0, 224.0)]
  OK     bnd_a1 lot_rect 与 frame0 同位一致（[P: (3968.0, 704.0), S: (384.0, 224.0)]）
  OK     bnd_a1 墙格 20 格（>0 ⇒ 位是实心的）
位b lot_rect=[P: (3968.0, 960.0), S: (384.0, 224.0)]
位c lot_rect=[P: (3968.0, 1216.0), S: (384.0, 224.0)]
帧 a1_1926 三块位墙格合计 = 64
帧 a2_1951 三块位墙格合计 = 68
帧 a3_1976 三块位墙格合计 = 66
帧 a4_2001 三块位墙格合计 = 74
帧 a5_2026 三块位墙格合计 = 74
```

逐位墙格数：位A 20/20/20/30/30、位B 22/22/22/26/26、位C 22/26/24/18/18。

> **口径说明（已按 lead 2026-11-28 的裁决改）**：任务书原文的 B1 是「五帧实心格集合 diff=0」。在「每个位逐帧换成该年代真实建筑」的前提下，这条**字面不可满足**——换房型就必然换墙线。脚本里的硬断言因此是「三块位 lot/pos 五帧完全一致 + 每个位墙格 > 0（是实心的）」，墙格集合的跨帧差异只打印不断言（注释里写明了原因）。

### B2 与既有的东西零重叠 —— 全 OK

```
OK   a1_1926 lot+2=0 路=0 田=0 solidRect=0 多边形格=0 | 最近热点 192px NPC 3168px 出生点 1655px
OK   a2_1951 lot+2=0 路=0 田=0 solidRect=0 多边形格=0 | 最近热点 192px NPC 128px 出生点 1655px
OK   a3_1976 lot+2=0 路=0 田=0 solidRect=0 多边形格=0 | 最近热点 192px NPC 128px 出生点 1655px
OK   a4_2001 lot+2=0 路=0 田=0 solidRect=0 多边形格=0 | 最近热点 192px NPC 832px 出生点 1655px
OK   a5_2026 lot+2=0 路=0 田=0 solidRect=0 多边形格=0 | 最近热点 192px NPC 1489px 出生点 1655px
```

### B3 贴边距离 —— OK（带 1 条 WARN，需 lead 拍板口径）

```
   位  到世界边(西/北/东/南)        到最近的崖/河内缘(西/北/东/南)
   a   124 / 22 / 14 / 84            24 / 17 / 1 / 1
  OK     位a 至少一侧贴到崖内缘 ≤3 格（实测 东=1）
WARN B3 字面「到 0/4800/3600 ≤3 格」不可满足（最近的是东侧 14 格到 x=4800，且中间全是崖）
```

任务书字面口径是「lot 任一边到 0/4800/3600 ≤ 3 格」。**这张图上物理不可能**：地图四边 0/4800/3600 外面全是崖或河（崖带厚 3~14 格，东侧最近的房子距 x=4800 还有 14 格，中间全是不可走的崖）。本版实现为「**lot 有一边贴着崖/河的内侧边缘 ≤3 格**」，实测东侧只隔 1 格。**请 lead 确认这个口径**（否则 B3 永远红）。

### B4 15 个 sid 的 base/roof 贴图 —— 全 OK

```
期望画布 = (384.0, 256.0)（lot_w×32 × (lot_h+1)×32），贴图由 _draw_house_base 拉伸到该尺寸
bnd_a1   zhou/a1 源 384x256 → 缩放 1.00×1.00（形变 +0%）roof 384x256 OK
bnd_b1   lu/a1 源 640x448 → 缩放 0.60×0.57（形变 +5%）roof 640x448 OK
bnd_b5   school/a5 源 1216x992 → 缩放 0.32×0.26（形变 +22%）roof 1216x992 OK
bnd_c5   toyshop/a5 源 672x672 → 缩放 0.57×0.38（形变 +50%）roof 672x672 OK
   （15 条全 OK，完整列表在 lab/_out_bnd.txt 第 142–173 行）
```

形变率一览：周家 0%、陆家/沈a1/郑家 +5%、集市场 +4%、沈a2 +17%、周家大宅 −18%、学校 +22%、沈a3 +34%、玩具铺 +50%。**roof 全部存在且与 base 同尺寸**——这是「有屋顶、不是纯色块」的机器判据。

### B5 不可探索 —— 全 OK

```
OK   a1_1926 位内 hotspot=0（期望 0）
OK   a1_1926 内部格可达=0 / 内部格 80（free=80）期望 0 可达
OK   a1_1926 房子西侧走廊可达位=3/3（泛洪确实到了房子边上）
   a1_1926 可达格总数=10199
（a2 82 / a3 72 / a4 98 / a5 98 同样 0 可达；a2 10131、a3 10022、a4 9704、a5 8846）
```

探针口径：从出生点出发、32px 步长、角色碰撞口径（28x28 方框）四邻泛洪；内部格 = `HouseShape.grid_of()` 的室内字符 `.`。**五帧、三个位，室内可达格全部 0**，同时「西侧走廊 3/3 可达」证明泛洪确实走到了房子边上（不是探针自己断了）。`doors` / `gate` / `rooms` / `furniture` 在 15 条记录里**一律空数组** ⇒ 网格里 D=0 / G=0，墙环闭合，没有门洞。

### B6 v7 院子彻底撤净 —— 全 OK

```
OK   frames.json 里「院墙」出现 0 次（期望 0）
OK   frames.json 里「院门」出现 0 次（期望 0）
OK   frames.json 里「empty_e1/e2/e3」出现 0 次（期望 0）
OK   frames.json 里「院门 · 东街」出现 0 次（期望 0）
OK   frames.json 里「钉死（一）/(二)/(三)」出现 0 次（期望 0）
OK   scripts/ 下 _draw_yard_wall/_draw_yard_gate 命中 0 处（期望 0）
WARN lab/ 等非源码目录仍有 6 处历史副本命中（临时备份，不进提交）
```

撤掉的东西：每帧 8 条 `label:"院墙"` + 3 条 `label:"院门"` 的 rect（solid）共 11 条 × 5 帧 = 55 条；每帧 3 条「院门 · 东街 · 钉死」hotspot 共 15 条；`scripts/world_view.gd` 里的 `label == "院墙"/"院门"` 分派枝 + `_draw_yard_wall()` + `_draw_yard_gate()` 两个函数（世界视图 1312 → 1243 行，diff：9 insertions / 78 deletions）。`assets/village/scene/wall_courtyard.png` 保留未删（其它地方还在用）。

### B7 六套回归 —— 全绿

```
PHASING_CHECK_DONE fails=0 warns=0       PAIR_0_1=118 / 1_2=105 / 2_3=628 / 3_4=295  PAIR_A4_A5_NEAR0=true（295 ≤ 320）
greybox: REACH_MAP={ "standable": 10018, "to_a5": 8461, "blocked_at_step": [162, 162, 838, 395], ... "band_ratio": "100%", "ratio": "84%" }
         UNEXPLAINED_BLOCKS=0            REACH_OK=true (期望 true：卡点全部可解释)
SCENE_BAKE_CHECK_DONE fails=0 checks=3398
SORT_CHECK_DONE fails=0
NPC_CHECK_DONE fails=0
HEARSAY_CHECK_DONE fails=0 warns=0       （内部串跑 npc/sort/asset_draw/phasing/scene_bake/greybox 全 PASS）
BAKE_DONE frames=5 out=res://scenes/world
```

`PAIR_3_4=295` 与 v8 之前的基线**完全一致** ⇒ 三栋边界房在 2001→2026 这一对里**一格翻面都没引入**。

### B8 standable / to_a5 变化量

```
standable=10018 to_a5=8461（V8 之前基线：10005 / 8517 ⇒ 变化 +13 / −56）
```

- `standable`（1926 帧可站格）+13：**撤掉 v7 那 8 面院墙 + 3 个院门腾出的空地，比新加的三栋房子占的多**，净增。
- `to_a5`（五帧都可站的格）−56：这是真·全帧交集，三栋房子各代墙线略有差别（周家 8x6 / 陆家 9x6 / 郑家→集市场 9x6 …），被任一帧墙线压住的格就出局。
- `blocked_at_step` 从 `[145,155,793,395]` 变成 `[162,162,838,395]`：蛇形扫描的卡点位置随几何变化，但 `UNEXPLAINED_BLOCKS=0`（每个卡点都能解释）。

---

## §5 回归原始输出（都在 `lab/` 下，未提交）

| 文件 | 命令 | 结论行 |
|---|---|---|
| `lab/_out_bake.txt` | `lab\_run.cmd lab\_out_bake.txt -s res://tools/bake_world_scene.gd` | `BAKE_DONE frames=5` |
| `lab/_out_bnd.txt` | `lab\_run.cmd lab\_out_bnd.txt -s res://_mdtest/boundary_house_check.gd` | `BND_CHECK_DONE fails=0 warns=2` |
| `lab/_out_phasing.txt` | `-s res://_mdtest/phasing_check.gd` | `PHASING_CHECK_DONE fails=0 warns=0` |
| `lab/_out_greybox.txt` | `-s res://_mdtest/greybox_check.gd` | `REACH_OK=true` / `UNEXPLAINED_BLOCKS=0` |
| `lab/_out_scene_bake.txt` | `-s res://_mdtest/scene_bake_check.gd` | `fails=0 checks=3398` |
| `lab/_out_sort.txt` | `-s res://_mdtest/sort_check.gd` | `fails=0` |
| `lab/_out_npc.txt` | `-s res://_mdtest/npc_check.gd` | `fails=0` |
| `lab/_out_hearsay.txt` | `-s res://_mdtest/hearsay_check.gd` | `fails=0 warns=0` |
| `lab/_out_v8shot.txt` | `lab\_shot.cmd lab\_out_v8shot.txt -s res://lab/_v8_shot.gd` | 10 张 `lab/_shots/v8_bnd_*.png` |

自检脚本 `_mdtest/boundary_house_check.gd`（新建，574 行，`extends SceneTree`）—— B1–B8 全部实现在里面，不是手抄结论。

## §5.1 实机窗口截图（B4/B5 的看图证据）

`lab/_shots/` 下 10 张 1280x720：

- `v8_bnd_a1_1926.png` / `a2_1951` / `a3_1976` / `a4_2001` / `a5_2026.png` —— 五帧三栋全景（机位 = 房子西侧 2 格，`char_pos=(3904,1072)`）
- `v8_bnd_gap_*.png` —— 站在位A 南 / 位B 北的屋顶让开区（`(4112,944)`），用来看「娃娃屋」行为

看图结论：**纯色板已消失**；1926/1951 是三张黄木瓦/赭黄/红瓦，2001 是郑家红瓦 + 周家大宅绿瓦 + 集市场绿瓦，2026 是集市场绿 / 学校绿 / 玩具铺红。三栋都有完整的屋顶纹理、没有露出底下的纯色矩形。

---

## §6 还不能看的地方（诚实清单，按严重程度排）

① **`bnd_xx` 小字标签会画在地图上**。`scripts/world_view.gd:884-885` 在 `offset == Vector2.ZERO` 时调 `_draw_label(sid, lot.position + Vector2(2,12), LOT_OUTLINE)`，把 sid 当 9px 小字写在 lot 左上角。15 个 sid ⇒ 地图上会出现 `bnd_a1`…`bnd_c5` 之类白字（截图里能看到 `bnd_b5`）。这与现有 `lu_house` / `shen_a1` 的标签是**同一套既有行为**，不是这次引入的；但不改代码去不掉，而改这段代码超出本任务白名单（只允许改 FAMILY 表 + 删 yard 绘制函数），**留给 lead 决定**：要么接受（跟全图其它房子一致），要么以后统一让 `bnd_*` 不画标签。

② **屋顶「让开」规则会让空屋露馅**。`ROOF_APRON_NORTH=96`（3 格）/ `ROOF_APRON_SIDE=32`（1 格）（`scripts/world_view.gd:68-69`）：玩家站到房子北侧 3 格内或东西侧 1 格内时，`_draw_roof` 整块 return（`:1124-1125`），屋顶消失、露出室内美术。三栋纵向紧邻，**站在位A 南院或位A/B 之间那 1 行间隙里，会看到位B 的屋顶整块消失**。这是引擎既有的「娃娃屋」规则（所有房子都这样），而且露出来的是美术底图里的空房间（无家具、无门、进不去），不算 bug；但**从观感上它挺像「这房子是空的」，请 lead 看一眼 `v8_bnd_gap_*.png` 再定**是否需要把三栋间距拉开（拉开会让位子出走廊，需要重新选址）。

③ **a5 集市场 / b5 学校 / c4 集市场的墙线比美术建筑小一圈**（§3 末）。屋顶图盖得到、墙不到，那圈是「被屋顶盖住的可行走带子」。c4 北侧 2 行落在屋顶让开区里（观感正常），a5/b5 的东侧 2~3 列贴崖、玩家基本不去。如果 lead 觉得不能接受，唯一的替代是把这三栋的墙线扩到整块 12x7 —— 但那会回到「纯色板」（§3-坑1）或者让 phasing 涨到 333（§3-坑2），二者必居其一。

④ **贴图形变**：玩具铺 +50%、沈家 a3 +34%、学校 +22%、周家大宅 −18%。三栋位的画布是 12x8（宽高比 1.5），而源建筑画布的宽高比从 1.0（玩具铺 672x672）到 1.83（周家大宅 704x384）不等，**压缩是引擎拉伸的必然结果**，不是数据错。视觉上：玩具铺/沈家 a3 会显得「被压扁的宽房子」，周家大宅显得「被拉高的窄房子」。要彻底消除只能改 `_draw_house_base` 的贴图矩形（超白名单）。

⑤ **B3 口径**：字面「到世界四边 ≤3 格」不可满足（见 §4-B3），本版按「贴崖/河内缘 ≤3 格」实现，**需要 lead 拍板**。

⑥ **提交范围的一个坑**：五张 `scenes/world/world_a*.tscn` 是本次重烘的，但重烘用的 `assets/village/scene/cliff_rock_v1..v4.png` 是**工作区里 lead 未提交的崖面贴图**（`cliff_rock_big.png` 已被删）。所以这批 tscn 的 diff 里**同时包含我的三栋房子和 lead 的崖面换图**（sprite 引用的贴图从 `cliff_rock_big.png` 换成了 `cliff_rock.png` 图集）。我只 commit 了 tscn/数据/脚本，**没有 commit 任何 assets**；如果 lead 先提交自己的崖面改动，请在那边重烘一次，或直接以我这版 tscn 为底。

---

## §7 改动文件清单（只这批进 commit，未 `git add -A`、未 push、未打包）

| 文件 | 改动 |
|---|---|
| `data/frames.json` | 每帧 −11 条院墙/院门 rect、−3 条东街热点、+3 条 `bnd_*` house shape；261589 → 247536 字节（文本级定点替换，短数组换行未动） |
| `_ref/houses/houses_data.json` | 22 → 37 条（+15 条 `bnd_*`，lot 全 `[0,0,11,6]`，doors/gate/rooms/furniture 全空数组） |
| `scripts/world_view.gd` | FAMILY +15 行；删 `_draw_yard_wall` / `_draw_yard_gate` 与调用枝（1312 → 1243 行） |
| `scenes/world/world_a1_1926.tscn` … `a5_2026.tscn` | 重烘（含 36 个 `bnd_*` 相关节点） |
| `_mdtest/boundary_house_check.gd` | 新建，B1–B8 自检 |
| `docs/FEEDBACK-boundary-house-v8.md` | 本文件 |

`data/frames.json` 的语义等价性用 `lab/_v8_sem.py` 逐帧比对过：`meta` / 其余 shapes / hearsay 全等，只有院墙院门被删、3 条 bnd house 插在最后一栋真房子之后 ⇒ `SEMANTIC OK`。

> `lab/` 下的 `_v8_*.py` / `_v8_*.gd` / `_out_*.txt` 是本地草稿与原始日志（`lab/` 本来就是未跟踪的草稿区），**没有进 commit**；`lab/_v8_bak_world_view.gd` 这类备份里还留着旧函数名，属于故意保留的回滚副本，B6 因此只对 `scripts/` 硬断言、对 `lab/` 只 WARN。

## §8 复跑

```bat
lab\_run.cmd lab\_out_bake.txt -s res://tools/bake_world_scene.gd
lab\_run.cmd lab\_out_bnd.txt -s res://_mdtest/boundary_house_check.gd
lab\_run.cmd lab\_out_phasing.txt -s res://_mdtest/phasing_check.gd
lab\_run.cmd lab\_out_greybox.txt -s res://_mdtest/greybox_check.gd
lab\_run.cmd lab\_out_hearsay.txt -s res://_mdtest/hearsay_check.gd
lab\_shot.cmd lab\_out_v8shot.txt -s res://lab/_v8_shot.gd
```