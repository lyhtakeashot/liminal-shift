# 装饰草稿 v3（台地 / 院子 / 空房）— 执行反馈

> 本文件原名 `FEEDBACK-dress-v1.md`，按 lead 的 v3 规格整体重写。
> v1（实心岩石块）在 `84b6df3`、v2（tan 顶面＋矩形台地）在 `914d601`，两版均已被本版取代。
> 提交信息：`feat(map): 装饰草稿 v3（台地/院子/空房）`（未 push）

## 0. 一句话结论

五帧共用**一套**装饰几何：**3 座台地**（只画 2 格厚崖带，顶面一个字都不画 ⇒ 顶面就是草地）、
**3 座院落围栏**（1 格厚、南边留 2 格门）、**3 间空房**（无门无家具无 interior 的纯 shell）。
新增实心 **424 格 / 每帧 43 条形状，五帧逐格完全一致**（`MISMATCH_DRESS=0`），**压田 0 格**
（`OVERLAP_FIELD=0`），引擎侧 NEW-1/2/3 三座台地全绿（顶面能站、崖带挡人、从主路 BFS 到顶面中心）。

## 1. 交付物

| 文件 | 说明 |
| --- | --- |
| `lab/_dress_v3.py` | 装饰生成器；无参打印计划，`--check` 落点体检，`--gates` 打印 GDScript 常量，`--selftest` 写盘器自洽（幂等 + houses 字节复现），`--write` 落盘（幂等：先按 note 剥离上批装饰、再收田、再插，重复跑字节一致） |
| `lab/_dress_verify.py` | D1 门禁（三级口径）+ `OVERLAP_FIELD`（NEW-4） |
| `lab/_v2_scan.py` | 落点可行性扫描（`python lab/_v2_scan.py 24 14`）；v3 的「田块可以收小」就是被它的结论逼出来的 |
| `data/frames.json` | 五帧各 +43 条 shapes、+3 条空房 hotspot；南半 5 个田块 rect 的 `h` 被改小（见 §2.3） |
| `_ref/houses/houses_data.json` | 3 个 shell：`empty_e1/e2/e3`（沿用 v2，未变） |
| `scenes/world/world_a{1..5}_*.tscn` | 重烘（427496 / 436594 / 463204 / 449720 / 496359 字节） |
| `_mdtest/dress_plateau_check.gd` | NEW-1/2/3 门禁（三座台地逐座判） |
| `_mdtest/dress_switch_check.gd` | D3 门禁（5×5 换帧不卡墙） |
| `_mdtest/_dress_shot.gd` + `lab/_dress_shots.py` | D5 实机截图 / 顶视图生成 |
| `lab/_shots/dress_a{1..5}.png`、`dress_shot_plateau.png`、`dress_shot_plateau_top.png`、`dress_shot_yard.png` | 交付图（路径与文件名未变） |

## 2. 几何（五帧逐字节相同）

### 2.1 三座台地

轮廓由「行块」拼成：内陆地侧逐级进出 1~2 格 ⇒ 崖带是阶梯状，不是矩形。
**顶面不生成任何形状**（上一版 `label:"山"` 的填充已删），所以顶面看到的就是底下原来的地面瓦片。

| 台地 | footprint（格） | 尺寸 | 内陆面（有崖带） | 坡道缺口（4 格） | 崖带格 / 坡肩格 |
| --- | --- | --- | --- | --- | --- |
| 西南台地 | `gx0..30 / gy90..111` | 31 宽 × 22 行 | 北、东 | 北 `gx9..12 / gy90..91` | 70 / 4 |
| 东南台地 | `gx119..149 / gy89..111` | 31 宽 × 23 行 | 北、西 | 北 `gx139..142 / gy89..90` | 72 / 4 |
| 东北台地 | `gx122..149 / gy23..36` | 28 宽 × 14 行 | 北、南、西 | 北 `gx136..139 / gy23..24` | 108 / 4 |

- 贴边：西南贴西沿（gx0）与南沿（gy111）；东南贴东沿（gx149）与南沿；东北贴东沿（gx149）。
  这几面**不放崖带**（玩家本来走不出边界），所以崖带只有内陆那 2~3 面，不会读成「围一圈墙」。
- 崖带：`polygon solid:true label:"崖"`，**恰好 2 格厚**，跟着阶梯轮廓走（每座拆成 7~9 个轴对齐矩形多边形）。
- 坡肩：缺口两侧各 1 格 `label:"坡肩"`（同样 solid，只换色）。
- 每座 5 个顶面校验点（`--gates` 输出），坡道外沿在主路一侧。

### 2.2 院子 / 空房

`empty_e1 gx96..107`、`empty_e2 gx110..121`、`empty_e3 gx124..135`，纵向 `gy39..45`；
院墙 `label:"围栏"` `#6b5a44` 1 格厚，南边留 2 格门；院内空房 lot 10×5 落在 `(x0+1, y0+1)`（px 3104/3552/4000, y1280）。
空房 `type:"house" solid:true`，`wings:[[0,0,10,5]]`、`doors/gate/partitions` 全空 ⇒ 网格 D=0/G=0、
外墙闭合，四角靠 28px probe 过不去（`scripts/*.gd` 没有 interior 场景系统 ⇒ 没门就是进不去）。
每间 1 条 hotspot（`reach:72`，title「空房 · … · 门锁着」）。

### 2.3 收田（本次唯一动了既有形状的地方）

南半 5 个田块 rect 只改 `h`，底边统一收到 `y=2848`（gy88 结束），位置与宽度不变：

| 原 rect | 新 rect | 帧 |
| --- | --- | --- |
| `[64,1888,512,1664]` | `[64,1888,512,960]` | a1/a2/a3 |
| `[960,1888,768,1664]` | `[960,1888,768,960]` | a1/a2/a3 |
| `[576,2080,384,1472]` | `[576,2080,384,768]` | a1/a2/a3 |
| `[1792,1888,192,1664]` | `[1792,1888,192,960]` | a1/a2/a3 |
| `[2176,1888,2624,1664]` | `[2176,1888,2624,960]` | a1/a2/a3 |

共 15 处（a4/a5 本来没有南半田块）。田块是 `solid:false` 纯装饰 ⇒ **不影响任何可站格**，
`blocked_at_step` 与 `to_a5` 的差值都没变（见 §3 D2）。gy89..110 现在是空地（荒地）。

## 3. 门禁

### D1 零卡墙（`lab/_dress_verify.py`，退出码 0）

| 口径 | 数字 | 判读 |
| --- | --- | --- |
| `MISMATCH_DRESS` | **0** | 本次 424 格装饰五帧逐格一致 ✅ |
| `OVERLAP_FIELD`（NEW-4） | **0** | 装饰压田块 0 格 ✅（`DRESS_SOLID_CELLS=424`、`FIELD_CELLS=4464`） |
| `MISMATCH_NO_HOUSE` | 64 | 既有债，未增加（见 §4） |
| `MISMATCH`（含 house 全量） | 6510 | 与改动前**逐格完全相同**（房屋按年代各自变形，仅信息用） |

实心格构成：崖带 250 / 坡肩 12 / 围栏 96 / 空房 66 = 424（每帧）。逐帧 standable 14958 / 14900 / 14820 / 14546 / 14361。

### NEW-1/2/3（`_mdtest/dress_plateau_check.gd`，引擎真判定，退出码 0，`checks=153`）

| 台地 | NEW-1 顶面 5 点 × 5 帧 | NEW-3 崖带 5 点 × 5 帧 | NEW-2 BFS（主路 → 顶面中心） |
| --- | --- | --- | --- |
| 西南台地 | 全 true | 全 false | `(15,50)` → `(12,101)` **连通 54 格** |
| 东南台地 | 全 true | 全 false | `(140,50)` → `(140,100)` **连通 50 格** |
| 东北台地 | 全 true | 全 false | `(137,46)` → `(136,30)` **连通 63 格** |

`DRESS_PLATEAU_OK=true`、`DRESS_PLATEAU_DONE fails=0 checks=153`。

### D2 `_mdtest/greybox_check.gd`

`REACH_OK=true`、`UNEXPLAINED_BLOCKS=0`、`HOTSPOTS_OK=true`、主路带 `288/288 = 100%`；
`standable=14575`、`to_a5=13087`（差 **1488**，与 v2 完全相同 ⇒ 新装饰在五帧同样不可站，零新增跨帧卡墙）；
`blocked_at_step=[145,155,793,395]` 与改动前逐位相同；`WALL_STOP_Y=880`、`WALL_BLOCKED=true`。

### D3 跨帧切帧（`_mdtest/dress_switch_check.gd`，退出码 0）

`DRESS_SWITCH_NEW_MISMATCH=0`、`WORST_PAIR=0`、`DEBT=52`、`OK=true`、`FULL_MISMATCH=6510`。
DEBT 52 而非 64：路标 8 格里的 `(25,54)(25,55)` 落在 a1–a3 周家 lot 内被 NOLOT 口径排除
⇒ 路标 6 方向×6 格=36 + 老井 4 方向×4 格=16。

### D4 六套回归（重烘后）

| 套件 | 结果 |
| --- | --- |
| `scene_bake_check` | `fails=0 checks=3325`（改前 3048；v1 3355、v2 3255 —— checks 随形状数变，记新数） |
| `phasing_check` | `fails=0 warns=0` |
| `sort_check` | `fails=0` |
| `npc_check` | `fails=0` |
| `hearsay_check` | `fails=0 warns=0`（内嵌 npc/sort/asset_draw/phasing/scene_bake 全 PASS） |
| `interior_check` | `RESULT: ALL PASS` |

### D5 图

- 顶视图 `lab/_shots/dress_a{1..5}.png`（洋红描边 = 本次新增；补画 house 墙格与 lot 框）。
  标题行现在写 `崖19 坡肩6 围栏15 空房3`（每帧）。
- 实机三张：`dress_shot_plateau.png`（a4 站在西南台地坡道缺口北侧朝南，缺口 4 格＋两侧坡肩清楚可见）、
  `dress_shot_plateau_top.png`（a1 站在西南台地顶面朝东，顶面 = 草地、东侧崖带阶梯清楚）、
  `dress_shot_yard.png`（a5 主路朝北看三座院子＋空房，南门 2 格开口可见）。

## 4. 既有债（一个既有形状都没动，待 lead 裁定）

| 债 | 格 | 来源 | 方向 |
| --- | --- | --- | --- |
| 路标 | `(25,54)(50,54)(81,54)(106,54)(25,55)(50,55)(81,55)(106,55)` | a4/a5 独有的 4 根 `type:"rect"` 立式「路标」（16×32, y=1732），28px probe 下每根压 2 格 | a1/a2/a3 → a4/a5 |
| 老井 | `(63,25)(64,25)(63,26)(64,26)` | a1 的「老井」是 `solid:true` circle r=32，a2–a5 同址改成非实心 | a2/a3/a4/a5 → a1 |

## 5. 丑的地方 / 缺口（老实记，没视觉判断力，只说数字和不满意的地方）

1. **崖带贴图已由 lead 接上**（`scripts/asset_draw.gd` 的 `POLYGON_TILE_KIND` 新增
   `"崖": "cliff_global"`），所以我截图里的崖带是层理岩面瓦；`坡肩` 仍是纯色 `#a2957a`，
   在实机里是两块比岩面亮的方形色块，**读起来像补丁**，不像坡道边的碎石。
2. **顶面完全空白**：一片草地上只围着一圈岩壁，中间没有任何内容。这是「顶面不上色」的直接后果，
   要让台地「像高处的平地」大概还需要散点石头/树/踩踏痕（本次没做，怕越界）。
3. **三座台地在顶视图上偏「空」**：崖带只有 2 格厚（70/72/108 格），顶面内部
   18×8 ~ 24×18 格全是空草地，图上信息密度低。
4. **东北台地的南侧还有一道崖带**（因为它只贴了东沿，北/南/西三面都在内陆），
   所以它比另两座更「像围起来的台子」；若要更省崖带，需要它贴到河边（gy13 起），
   但 a3/a4/a5 的东侧田块 `[3600,320,880,384]`（gx112..139 / gy10..21）挡着，得再收一次田。
5. **三座院子一字排开、三间房一模一样**（都在 gy39..45 的 7 行带里，间隔 2 格），
   读起来像新建的排屋；这是「零违禁 + 零田块 + 五帧一致」交集里唯一能放 3 间 10×5 空房的地方。
6. **空房的「里头是空的」在画面上看不出**：house base 把整块 lot 铺成屋顶，只能靠 hotspot 文案说。
7. 既有现象（非本次引入）：`_draw_prop` 会无条件把 `label` 当文字画在地图上，画面里有「路标」二字。

## 6. 需要 lead 知道的两件事

1. **收田是「改既有形状」**：动的是 5 个田块 rect 的 `h`（15 处，a1/a2/a3 各 5 处）。
   v2 里「3 座台地几何不可能」的结论靠这一步解除；田块 `solid:false`，所以格级可达性没受影响，
   D1/D2/D3 的数字都能证明。若 lead 只想要「不动既有形状」的版本，回滚这 15 处即可（生成器里
   删掉 `shrink_fields` 调用，其余逻辑不变，但那样西南/东南两座台地就放不下）。
2. **东北台地的崖带比另两座多一面**（南面也多一道），因为北面是河、东面才是边界。
   若要它只留一面崖带，需要把台地抬到 gy13 起并再收东侧田块（`[3600,320,880,384]`）。

## 7. 复现

```bat
python lab\_dress_v3.py                 :: 打印计划
python lab\_dress_v3.py --check         :: 落点体检（违禁/压田/门禁点/台地几何）
python lab\_dress_v3.py --gates         :: 打印 _mdtest 门禁需要的常量
python lab\_dress_v3.py --selftest      :: 写盘器自洽（幂等 + houses 字节复现）
python lab\_dress_v3.py --write         :: 落盘（剥离旧装饰 + 收田 + 插入，幂等）
python lab\_dress_verify.py             :: D1 + OVERLAP_FIELD
:: 改完 data/** 必须先 --import 再跑 GDScript
"<GODOT>" --headless --path . --import
"<GODOT>" --headless --path . -s res://_mdtest/dress_plateau_check.gd
"<GODOT>" --headless --path . -s res://_mdtest/dress_switch_check.gd
"<GODOT>" --headless --path . -s res://_mdtest/greybox_check.gd
"<GODOT>" --headless --path . -s res://tools/bake_world_scene.gd -- --frame a5_2026
python lab\_dress_shots.py
"<GODOT>" --path . -s res://_mdtest/_dress_shot.gd      :: 窗口模式，--headless 拿不到 framebuffer
```