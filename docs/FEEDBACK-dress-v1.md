# 装饰草稿 v2（台地 / 院子 / 空房）— 执行反馈

> 本文件原名 `FEEDBACK-dress-v1.md`，现按 lead 的 v2 规格整体重写（v1 的「实心岩石块」思路已作废，
> 依据：用户澄清「我说的山是星露谷的山体类型（类似于一个高处的平地）」）。
> 提交：`feat(map): 装饰草稿 v2（台地/院子/空房）`（v1 在 `84b6df3`，本提交在其之上；未 push）

## 0. 一句话结论

五帧共用**一套**装饰几何：**1 座台地（可走顶面 + 一圈崖带 + 1 个 4 格坡道 + 南沿岩面 + 落影）**、
**3 座院子围栏（1 格厚、南边 2 格门）**、**3 间空房（无门无家具无 interior 的纯 shell）**。
新增实心 **274 格，五帧逐格完全一致**（`MISMATCH_DRESS=0`），**压田 0 格**（`OVERLAP_FIELD=0`），
引擎侧 `NEW-1/2/3` 全绿（顶面能站、崖带挡人、从主路 BFS 33 格走到顶面中心）。

## 1. 交付物

| 文件 | 说明 |
| --- | --- |
| `lab/_dress_v2.py` | 装饰生成器；无参打印计划，`--check` 落点体检，`--selftest` 空装饰写盘字节比对，`--write` 落盘（幂等：先按 note 剥离上批装饰再插，重复跑结果字节一致） |
| `lab/_dress_verify.py` | D1 门禁 + `OVERLAP_FIELD`（三级口径：全部 / 不含房 / 只含本次装饰） |
| `lab/_v2_scan.py` | 落点可行性扫描（剥离旧装饰后按 w×h 列零冲突空窗，`python lab/_v2_scan.py 24 14`） |
| `data/frames.json` | 五帧各 +29 条 shapes（台地 11 + 围栏 15 + 空房 3）、+3 条空房 hotspot；**既有形状一个没动** |
| `_ref/houses/houses_data.json` | +3 个 shell：`empty_e1/e2/e3`（`doors/gate/partitions/rooms/furniture` 全空、`clue` 空） |
| `scenes/world/world_a{1..5}_*.tscn` | 重烘（473710 / 482814 / 509410 / 446630 / 493329 字节） |
| `_mdtest/dress_plateau_check.gd` | NEW-1/2/3 门禁 |
| `_mdtest/dress_switch_check.gd` | D3 门禁（跨帧切帧不卡墙） |
| `_mdtest/_dress_shot.gd` + `lab/_dress_shots.py` | D5 截图与顶视图生成 |
| `lab/_shots/dress_a{1..5}.png`、`dress_shot_plateau.png`、`dress_shot_plateau_top.png`、`dress_shot_yard.png` | 交付图 |

## 2. 几何（五帧逐字节相同）

**台地「东岭台地」**：`gx110..133 / gy23..36`（24×14 格 = 768×448px，px 3520,736 → 4288,1184），
全图**唯一**一处能放下 20×30 格级零冲突空窗的位置（`lab/_v2_scan.py` 全表扫出，见 §6）。

| 部件 | 类型 | solid | 范围 |
| --- | --- | --- | --- |
| 落影 | polygon(label 空, `#201c1466`) | false | footprint 东南各外扩 16px（纯视觉，不挡人） |
| 顶面 | polygon `label:"山"` `#8f8365` | **false**（可站） | gx110..133 / gy23..36 |
| 崖带北 | polygon `label:"崖"` `#4a443a` | true | gx111..132 / gy24..25 |
| 崖带南 | 同上 | true | gx111..132 / gy34..35 |
| 崖带西 | 同上 | true | gx111..112 / gy26..33 |
| 崖带东·上/下 | 同上 | true | gx131..132 / gy26 与 gy33 |
| 坡肩 ×2 | polygon `label:"坡肩"` `#9d9276` | true | gx131..132 / gy27 与 gy32 |
| **坡道缺口** | —（不放崖带） | 空 | gx131..132 / **gy28..31（4 格）**，朝东空地，出口 → 主路 |
| 南沿岩面 | polygon(label 空, `#5f5648`) | false | gx111..132 / gy34..35（叠在南崖带上，纯视觉） |
| 南缘亮线 | polygon(label 空, `#c8b98c`) | false | gx110..133 / gy36 |

**院子 ×3**（`empty_e1` gx96..107、`empty_e2` gx110..121、`empty_e3` gx124..135，纵向均为 gy39..45）：
院墙 `label:"围栏"` `#6b5a44`、1 格厚、**南边留 2 格门**居中；院内空房 lot 10×5 落在 `(x0+1, y0+1)`。

**空房**：`type:"house"`, `solid:true`，`wings:[[0,0,10,5]]`、`doors/gate/partitions` 全空
⇒ 网格 D=0/G=0、外墙闭合、四角靠 28px probe 过不去（`scripts/*.gd` 里没有 interior 场景系统，
所以「没门」就是「进不去」，不存在缺场景的崩溃面）。每间 1 条 hotspot（`reach:72`，
title「空房 · … · 门锁着」，文案讲锈锁/钉窗/里头是空的）。

## 3. 门禁

### D1 零卡墙（`lab/_dress_verify.py`，退出码 0）

| 口径 | 数字 | 判读 |
| --- | --- | --- |
| `MISMATCH_DRESS` | **0** | 本次装饰五帧逐格一致 ✅ |
| `OVERLAP_FIELD` | **0** | 压田块 0 格（v1 的 366 格已清零）✅ |
| `MISMATCH_NO_HOUSE` | 64 | 既有债，未增加（见 §4） |
| `MISMATCH`（含 house 全量） | 6510 | 与改动前**完全相同**（房屋按年代各自变形，仅信息用） |

### NEW-1/2/3（`_mdtest/dress_plateau_check.gd`，引擎真判定，退出码 0）

| 项 | 结果 |
| --- | --- |
| NEW-1 顶面 5 点 `is_walkable()`，5 帧 × 5 点 | **true**（bad=[]） |
| NEW-3 崖带 5 点 `is_walkable()` | **false**，5 帧全挡（bad=[]） |
| NEW-2 主路 `(137,46)` → 顶面中心 `(121,29)` BFS（只走五帧都能站的格） | **连通，33 格** |
| 逐帧可站格 | a1 15108 / a2 15050 / a3 14970 / a4 14696 / a5 14511 |

### D2 `_mdtest/greybox_check.gd`

`REACH_OK=true`、`UNEXPLAINED_BLOCKS=0`、`HOTSPOTS_OK=true`、主路带 `288/288 = 100%`、比值 90%；
`standable=14766`、`to_a5=13278`（差 **1488** = 装饰在五帧同样不可站，→ 零新增跨帧卡墙）；
`blocked_at_step=[145,155,793,395]` 与改动前**逐位相同**；`WALL_STOP_Y=880`、`WALL_BLOCKED=true`。

### D3 跨帧切帧（`_mdtest/dress_switch_check.gd`，退出码 0）

`DRESS_SWITCH_NEW_MISMATCH=0`、`WORST_PAIR=0`、`DEBT=52`、`OK=true`；`FULL_MISMATCH=6510`
（与 Python 口径互证）。DEBT 52 而非 64：路标 8 格里的 `(25,54)(25,55)` 落在 a1–a3 周家 lot 内被
NOLOT 口径排除 ⇒ 路标 6 方向×6 格=36 + 老井 4 方向×4 格=16。

### D4 六套回归（重烘后）

| 套件 | 结果 |
| --- | --- |
| `scene_bake_check` | `fails=0 checks=3255`（改动前 3048，v1 时 3355；checks 随形状数变，记新数） |
| `phasing_check` | `fails=0 warns=0` |
| `sort_check` | `fails=0` |
| `npc_check` | `fails=0` |
| `hearsay_check` | `fails=0 warns=0`（内嵌 npc/sort/asset_draw/phasing/scene_bake 全 PASS） |
| `interior_check` | `RESULT: ALL PASS` |

### D5 图

顶视图 `lab/_shots/dress_a{1..5}.png`（洋红描边 = 本次新增；图内补画 house 墙格与 lot 框，
否则空房在顶视图上看不出来）；实机 `dress_shot_plateau.png`（坡道口）、`dress_shot_plateau_top.png`
（人站在顶面）、`dress_shot_yard.png`（主路朝北看三座院子）。

## 4. 既有债（未动，待 lead 裁定）

| 债 | 格 | 来源 | 影响方向 |
| --- | --- | --- | --- |
| 路标 | `(25,54)(50,54)(81,54)(106,54)(25,55)(50,55)(81,55)(106,55)` | a4/a5 独有的 4 根 `type:"rect"` 立式「路标」（16×32, y=1732），28px probe 下每根压 2 格 | a1/a2/a3 → a4/a5 |
| 老井 | `(63,25)(64,25)(63,26)(64,26)` | a1 的「老井」是 `solid:true` circle r=32，a2–a5 同址改成非实心 | a2/a3/a4/a5 → a1 |

lead 已决定白名单放行；本次**一个既有形状都没改**，`MISMATCH_NO_HOUSE` 仍是 64（与改动前逐格相同）。

## 5. 丑的地方 / 缺口（老实记）

1. **山和崖是纯色块，没有贴图**。`AssetDraw.POLYGON_TILE_KIND`（`scripts/asset_draw.gd:100`）
   只认 河/路/岛 ⇒ `label:"山"/"崖"/"坡肩"` 全走 `draw_colored_polygon`。所以台地在实机里是
   「一大块浅褐平面 + 一圈深褐边 + 南边一条稍亮的岩壁带 + 一圈 16px 落影」，
   **读起来更像水泥台/围墙院子，不像土层断面**。要好看必须补 `textures/shapes` 或新增地表瓦片
   （属于美术缺口，不是我能改的渲染代码）。
2. **台地相对角色很大**（24×14 格 vs 32px 小人），顶面 18×8 格的空地几乎全空，只有崖带一圈有信息量。
   形状是直角矩形（北沿的锯齿轮廓试过一版，实机里读成「一排三角齿」，已退回直边）。
3. **空房的「里头是空的」在画面上看不出**：house base 把整个 lot 铺成屋顶，只能靠 hotspot 文案说。
4. **只做成 1 座台地**（规格要 3 座，东南/西南/东北各一）——南半与西侧在零田块条件下没有空间，见 §6。
5. **三座院子全挤在东侧一条 5 行横带上**（gy39..45），是「零违禁 + 零田块 + 五帧一致」三者交集里
   唯一能放 3 间 10×5 空房的地方，排布读起来是「三间一模一样的新房一字排开」，不像自然村落。
6. 既有现象（非本次引入）：`_draw_prop` 会无条件把 `label` 当文字画在地图上，所以画面里有「路标」二字。

## 6. 必须由 lead 裁定的两件事

1. **3 座台地在现有田块下几何不可能**。`lab/_v2_scan.py` 全图扫零冲突窗口（剥离装饰后）：
   24×16 只有 `gy22..30 / gx109..126`；20×14 只有 `gy22..32 / gx109..130`；18×12 只有 `gy22..34 / gx109..132`。
   a1/a2 的田块 rect（`[64,1888,512,1664]`、`[960,1888,768,1664]`、`[576,2080,384,1472]`、
   `[1792,1888,192,1664]`、`[2176,1888,2624,1664]`）把南半 gy59..110 铺满，南半零田块区只剩
   gx0..1 / 54..55 / 62..67（竖车道旁 6 格宽）。三选一：
   (a) 允许台地压田瓦（v1 的 366 格就是这样，视觉上是「田里冒出一块岩台」）；
   (b) 只保留 1 座（当前交付）；
   (c) 授权我删/缩 a1/a2 的田块 rect（会动既有形状，我不自己决定）。
2. **空房/院子的空间同理**：零田块条件下可用的成排空地只有东侧 gy39..45 那 5 行，
   所以 3 间房一字排开、院子只有 7 格深。若要多排/更自然的布局，同样需要 (a)/(c) 之一。

## 7. 复现

```bat
python lab\_dress_v2.py                 :: 打印计划
python lab\_dress_v2.py --check         :: 落点体检（违禁/压田/门禁点）
python lab\_dress_v2.py --selftest      :: 空装饰写盘，断言两文件字节不变
python lab\_dress_v2.py --write         :: 落盘（幂等）
python lab\_dress_verify.py             :: D1 + OVERLAP_FIELD
:: 改完 data/** 必须先 --import 再跑 GDScript
"<GODOT>" --headless --path . --import
"<GODOT>" --headless --path . -s res://_mdtest/dress_plateau_check.gd
"<GODOT>" --headless --path . -s res://_mdtest/dress_switch_check.gd
"<GODOT>" --headless --path . -s res://tools/bake_world_scene.gd -- --frame a5_2026
python lab\_dress_shots.py
"<GODOT>" --path . -s res://_mdtest/_dress_shot.gd      :: 窗口模式，--headless 拿不到 framebuffer
```