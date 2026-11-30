# FEEDBACK · house-variants（残屋无室内 + 磨坊两态）

任务：`docs/PROMPT-house-variants-exec.md`。范围：A 项 `lu_a3` 残屋不许触发室内视图；B 项 `mill_a3` 合拢/敞开两态。

改动文件（全部在白名单内）：
`_ref/houses/houses_data.json`、`scripts/house_shape.gd`、`scripts/world_view.gd`、
`_mdtest/house_variant_check.gd`（新）、`_mdtest/roofless_check.gd`（新）、本文件。
未碰：`scripts/camera_rig.gd`、`scripts/main.gd`、`scripts/timeline.gd`、`scripts/frame_data.gd`、
`data/frames.json`、`assets/**`、`_mdtest/greybox_check.gd`、`lab/_greybox_baseline.txt`。

---

## A. `lu_a3`：残屋不该有「室内」

**实现方式**：数据键 + 渲染/判定双跳。

1. `_ref/houses/houses_data.json` 的 `lu_a3` 记录里加 `"roofless": true`（紧挨已有的 `"ruin": true`）。
   按任务书要求新开一个键，**没有**复用 `ruin` —— `ruin` 目前在 `scripts/` 里没有任何读取点（院子杂草是从
   `_base.png` 像素判的），语义上是「这栋已塌」，而 `roofless` 是「这栋没有屋顶/没有室内」，
   两者将来可能分开（例如某栋塌了一半但还有屋顶残段）。
2. `scripts/house_shape.gd`：`static func is_roofless(data: Dictionary) -> bool` → `bool(data.get("roofless", false))`。
3. `scripts/world_view.gd`：
   - `refresh_interior()` 里拿到 `data` 之后 `if HouseShape.is_roofless(data): continue` ——
     `interior_house` 保持空、`_iv_target` 落 0、`_iv_hole` 保持 `Rect2()`，于是既不挖洞也不起黑幕；
   - `_draw_roof()` 里 `if HouseShape.is_roofless(data): return` —— 残屋本来就没有屋顶可取（lu 的
     `a3_roof.png` 其实画的是别人家的屋顶平面），跳过之后屋内屋外都只看到地基和残墙。

**为什么放在这两处**：`interior_house` 是「有没有室内」的唯一真源（`is_interior()` 直接 `return interior_house != ""`），
在它被赋值的那一个 `continue` 上掐掉，比在 `_player_inside()` 里返回 false 更干净 —— 后者会让
`_iv_target` 的分支照跑、还会影响「洞口/黑幕」的边界计算。挡人完全不受影响：`solid_rects` 与
`wall_render_cells` 一字未改（R4 逐格比对 41 格全等）。A2 帧仍走 `lu_a2` 记录，房间照旧。

---

## B. `mill_a3`：合拢（看不出龛）/ 敞开（现状）

**数据格式**（`_ref/houses/houses_data.json`，`mill_a3` 记录，`"name"` 之后）：

```json
"open_when": "mill::账桌",
"sealed_walls": [[1, 1], [1, 2], [1, 3], [1, 4]],
```

- `open_when`：转态条件，值就是 `EvidenceStore.furniture_key(mill_a3, 账桌)` 的结果，**不是新造的词**；
  没收集 ⇒ 合拢，收集了 ⇒ 敞开。留空/缺省时按 `sealed` 恒成立处理（合拢），避免配置写一半时出现
  「龛看得到但墙不挡人」的半态。
- `sealed_walls`：两态唯一不同的那几格。`wings/lot/rooms/partitions/doors/gate/furniture` 两态**同一份对象**（V6e 逐键比对）。

**实现方式**：`HouseShape.house(id)` 内部返回状态变体，调用点一行不改。

```gdscript
static func house(id: String) -> Dictionary:
    var d := load_all().get(id, {})
    if d.is_empty(): return d
    return _state_variant(d)
```

`_state_variant()` 只在 `sealed_walls` 非空且当前为合拢态时，`duplicate(false)` 出一份浅拷贝并塞 `"sealed"` 键；
敞开态直接返回缓存里的原字典（零拷贝、零分配）。所以：

- `wall_render_cells` / `solid_rects` / `hotspots` / `furniture_rects` / `grid_of` / `room_rects` / `lot_rect`
  全部照旧读 `data`，谁都不用知道有「两态」这回事；
- 合拢态那 4 格在 `grid_of` 里先被涂成 `'#'`，再在 `_classify_walls()` 里**从「墙」集合里摘出去、
  按「也算室内」参与邻居判定**，最后以 `WALL_FULL(32)` 追加回墙集合。这两步是 D1 铁律的关键：
  先摘出去，是为了让 x=0 的院墙 / y=5 的隔墙保持敞开态的高度分类（否则封墙会把它们判成半高，
  一堵墙突然塌成 16px 高的「墙顶」）；追加回去，是为了保证 `wall_render_cells` 与 `solid_rects`
  逐格相等（69 = 65 + 4，V1c/V2c 都验了）。
- `_wall_cache` 的键从 `sid` 改成 `"%s|%d" % [sid, sealed.size()]` —— 否则跨状态命中旧缓存，
  收集证据后会继续画着合拢态的墙。

**渲染**：`_draw_art_wall_strips()` 里，封墙格不再贴自己那段图（那段就是龛，贴出来等于白封），
而是改用**东邻格同一行的 64px 墙带**来补：同样的源图、同样的 dst（含向上 32px 的墙身），
纹理连续、看不出拼接，也不需要动 `assets/**`（任务书禁止改 PNG）。
合拢/敞开两张截图的像素差 = 3791 px，bbox 正好 `(384,88)-(415,215)` = 32×128 = 那 4 格，
**其余 0 像素不同** —— 也就是「除了那 4 格，两态画面完全一致」有像素级证据。

**合拢态下暗龛为什么「不存在」**：`furniture` 里那件的 `hidden_until` 本来就是 `mill::账桌`，
`hotspots()` 与 `furniture_rects()` 都会过滤 ⇒ 合拢态既不画也不可点（V4c/V4d），
敞开态自然出现（V5c/V5d）。**没有为它写任何额外逻辑**，也没有把「龛」和「封墙」绑在一起，
所以将来若有人把 `hidden_until` 改成别的键，封墙仍然按自己的条件走。
账桌（`[3,1,1,4]`）与凳（`[4,2,1,3]`）两态都在 `furniture_rects` / `hotspots` 里（V4a/V4b/V5a/V5b）。
注：凳在原始数据里 `"clue": false`，两态都不可点（既有规格，不是本任务改的）。

**切换时机**：`house()` 每次调用都重新算条件，主循环里 `timeline`/`frame_data` 的缓存按帧才重建，
所以屋内检视完账桌的**那一刻**（同一帧内下一次 `_collect_front`/`hit_test` 就会拿到敞开态），
不跳帧、不重进 —— V6c 直接在同一进程里 `try_collect` 后立刻断言 `house()` 已翻态。

**已知边界**：`scripts/frame_data.gd` 在加载一帧时会把 `solid_rects` 烘焙进帧数据（第 58 行），
它不按状态刷新；但那 4 格在**两态都是墙**（合拢态由我封，敞开态本来就被 x=0/x=2/y=0/y=5 包着），
所以烘焙值不会让玩家走进龛里 —— 也就是说这个缝隙对玩法无影响（V7d 合拢/敞开都验了不可达）。
要彻底消掉它得改 `frame_data.gd`（禁用文件），已记在这里给 lead 判断。

---

## 门禁原始输出

### `_mdtest/house_variant_check.gd`

```
=== 磨坊 a3 两态门禁 V1–V8 ===
KEY furniture_key(mill_a3, 账桌) = mill::账桌
POS = (1024.0, -64.0)（房基落点，故意非整格对齐）
PASS V0a houses_data.json 里有 mill_a3
PASS V0b open_when = mill::账桌（必须等于归一键）
PASS V0c sealed_walls = [[1, 1], [1, 2], [1, 3], [1, 4]]
PASS V0d 起跑时账桌未入档 ⇒ 合拢态
PASS V0e 合拢态 house() 带 sealed（4 格）
PASS V1a 合拢态四格都在 wall_render_cells（缺 []）
PASS V1b 合拢态四格都在 solid_rects（缺 []）
PASS V1c 合拢态 wall_render_cells 与 solid_rects **逐格相等**（69 格，D1）
PASS V1d 封墙格的高度 = WALL_FULL(32)，不是「只看得到墙顶」的半高
PASS V4a 合拢态账桌可检视（hotspots）
PASS V4b 合拢态凳在场（furniture_rects；数据 clue=false，两态一样不可点）
PASS V4c 合拢态暗龛不可检视（hotspots 里没有「墙基暗龛」）
PASS V4d 合拢态暗龛不在 furniture_rects（不画、不挡路）
PASS V7a 合拢态四格中心 is_free == false（能站的：[]）
PASS V6a 收集账桌返回新卡/新观察（res=1）
PASS V6b 账桌已入档
PASS V6c 不跳帧、不重进：house() 立刻变敞开态（sealed 键消失）
PASS V6d 敞开态 sealed 为空
PASS V6e 两态 wings 完全相同（同一份对象，差异只有那 4 格）
PASS V6e 两态 lot 完全相同（同一份对象，差异只有那 4 格）
PASS V6e 两态 rooms 完全相同（同一份对象，差异只有那 4 格）
PASS V6e 两态 partitions 完全相同（同一份对象，差异只有那 4 格）
PASS V6e 两态 doors 完全相同（同一份对象，差异只有那 4 格）
PASS V6e 两态 gate 完全相同（同一份对象，差异只有那 4 格）
PASS V6e 两态 furniture 完全相同（同一份对象，差异只有那 4 格）
PASS V2a 敞开态四格不在 wall_render_cells（还在的：[]）
PASS V2b 敞开态四格不在 solid_rects（还在的：[]）
PASS V2c 敞开态 wall_render_cells 与 solid_rects **逐格相等**（65 格，D1）
      ---- 合拢态墙 69 格 → 敞开态墙 65 格（差 4）
PASS V5a 敞开态账桌可检视（hotspots）
PASS V5b 敞开态凳在场（furniture_rects）
PASS V5c 敞开态暗龛可检视（hotspots 里出现「墙基暗龛」）
PASS V5d 敞开态暗龛出现在 furniture_rects
PASS V3a 只出现在合拢态的家具条目：[]
PASS V3b 只出现在敞开态的家具条目只有暗龛：["暗龛|1056, -32, 32, 128"]
PASS V7b 敞开态四格中心 is_free == true（卡住的：[]）
PASS V7c 可达性自检：从院子走得到账桌前 (3,2)（起点 (0, 15)，走过 311 格）
PASS V7d 敞开态四格仍不可达（被墙包着；走进去的：[]）
PASS V8a 其余 21 栋：逐格相同
      ---- ["mill_a2"] 的家具列表在收集账桌后多出自己那件暗龛 —— 这是 niche_hidden_check N1–N5 的既有规格（hidden_until 按同族证据键过滤），不是本任务引入的差异
PASS V9a EvidenceStore 已清空（本脚本从不 save）
PASS V9b user://evidence_archive.json 存在性与开跑时一致（false）
PASS V9c res://.evidence_archive.json 存在性与开跑时一致（false）

HOUSE_VARIANT_DONE fails=0 checks=41
```

### `_mdtest/roofless_check.gd`

```
=== 残屋门禁 R1–R5（lu_a3 = 废墟，A2 帧同坐标仍是室内） ===
AUDIO_READY streams=16 buses=Master,Ambient,SFX ambient= missing=
PASS R0a houses_data.json 里有 lu_a3
PASS R0b lu_a3 的 "roofless" = true（任务书 A 项要求的数据键）
PASS R0c is_roofless(lu_a3) = true
PASS R0d is_roofless(lu_a2) = false（同位置的完好房子）
PASS R5 全库 22 栋里带 roofless 的：["lu_a3"]
PASS R4a lu_a3 solid_rects = 41 格，逐格与改前一致
PASS R4b mill_a3 不是残屋（A 项只碰陆家）
alpha=1.00 iv_t=0.00
PASS R1a A3 帧 lu_a3 落点 = (2624.0, 768.0)（(2624.0, 768.0)）
PASS R1b 站在 lu_a3 占地内：interior_house 为空（不触发室内视图）
PASS R2a 同一次：_iv_target = 0.0（不落黑幕）
PASS R1c is_interior() = false
PASS R2b 洞口 = ZERO（没有可挖的室内区）
PASS R3a A2 帧同坐标：interior_house = lu_a2（房间还是房间）
PASS R3b is_interior() = true
PASS R3c _iv_target = 1.00（= interior_alpha，黑幕该起来）
PASS A3 帧磨坊屋内：interior_house = mill_a3（skip 只认那一栋）
PASS R7 再回到 lu_a3 占地：interior_house 又为空（）

ROOFLESS_DONE fails=0 checks=17
```

---

## 既有 8 套检查（改后重跑）

| 检查 | 末行 |
| --- | --- |
| greybox | `REACH_MAP={ "standable": 9665, ... }` / `UNEXPLAINED_BLOCKS=0` / `REACH_OK=true`（该脚本没有 `*_DONE` 行，最后一行内容是 `CLUE_CHECKS_DEFERRED=A2-A5 空帧占位…`） |
| scene_bake | `SCENE_BAKE_CHECK_DONE fails=0 checks=3064` |
| interior | `RESULT: ALL PASS` |
| door_walk | `DOOR_WALK_DONE fails=0 checks=68 doors=103` |
| furniture_solid | `FURN_SOLID_DONE fails=0` |
| furn_check | `FURNCHK_DONE matched=176 mism=0` |
| niche_hidden | `NICHE_HIDDEN_DONE fails=0 total=21` |
| phasing | `PHASING_CHECK_DONE fails=0 warns=0` |

顺带跑的：`HOUSE_ART_CHECK_DONE checks=99 fails=0`、`ASSET_DRAW_CHECK_DONE fails=0`、
`FURN_CACHE_DONE fails=0 total=5`、`SORT_CHECK_DONE fails=0`、
`INTERIOR_FRAME_SWITCH_DONE fails=0`、`L10N_CHECK_DONE fails=0`。

### greybox 基线对比

```
改前：standable 9665  to_a5 8237  blocked_at_step [145, 118, 768, 397]  band 240/240  a3 solids=717
改后：standable 9665  to_a5 8237  blocked_at_step [145, 118, 768, 397]  band 240/240  a3 solids=721
```

**`standable` 没有变成 9661，而是原地 9665。** 实测原因是那 4 格在**两态都是墙**：合拢态由我封，
敞开态本来就被 x=0 院墙、x=2 隔断、y=0 北墙、y=5 隔断包着，从来没被走进去过 ⇒ 从来没被算进
可站立格。所以任务书预估的「9665→9661」在这个实现下不成立；**我没有改基线文件**，
按规矩交给 lead 判断。

唯一红的是 `_mdtest/door_check.gd` 的基线指纹（不是行为）：
`a3_1976 solid_rects=721/717 sha=863ffa7671d3 基线 sha=19437c7bc5b4`。
需要在 `lab/_greybox_baseline.txt` 把 `solids`/`solids_sha12` 换成 `721` / `863ffa7671d3`（禁用文件，我没动）。

---

## 截图（`lab/_shots/`）

| 文件 | 内容 |
| --- | --- |
| `lab/_shots/mill_a3_closed.png` | 磨坊 a3，账桌未入档：西侧 `x=1,y=1..4` 是砖墙，看不出龛 |
| `lab/_shots/mill_a3_open.png` | 同一位置、只多了证据：那 4 格变回浅色龛（可见三层墙 + 底部黑洞） |
| `lab/_shots/lu_a3_nointerior.png` | 玩家站在 lu_a3 地基里：没有黑幕、没有室内视图，残墙照旧画着 |

驱动脚本 `lab/_shot_variants.gd`（`lab/` 被 `.gitignore:84` 忽略，没进提交；重跑法见任务书 §5 去掉 `--headless`）。
两张磨坊图做像素差：3791 px、bbox 正好那 4 格，其余 0 像素不同。

**我亲眼看的时候觉得不对劲的地方**：

1. 合拢态那 4 格是「搬邻居的墙带」补的（任务书禁止改 `assets/**`，我造不出真正的无龛墙面图）。
   1× 看不出问题，但放大到 7× 能看到补丁列两侧各有一条偏深的竖缝（补的条压过了邻格的边缘阴影），
   顶端 32px 又来自上方那格隔断的图，明暗比邻墙差半档 —— 就是「看得出这里有块补丁」。
2. `lu_a3` 的地板还是一整块完整的棕色，20 格塌掉的墙都空了、地板却没破 —— 这是原图就有的
   （`a3_base.png` 的地板没做残破版），不属于本次改动，但站在残屋里看会显得「房没了、地还在」。
3. `lu_a3` 画面左侧草地里有块孤零零的白方块（世界坐标约 `(155,280)` 屏幕点），跟残屋无关、
   也不像这次改动引入的，像是某个道具/占位图，建议另行确认。

---

## 我认为最可能被用户否掉的一点

**合拢态「看得出是补出来的墙」。** 用户的要求是「整堵墙，看不出有龛、看不出两层」，而我的做法是把
东邻格的墙带贴过来盖住那 4 格 —— 像素级上确实没有龛、没有两层，但放大能看到两条竖缝和顶部的
明暗接缝。审美上严苛的验收很可能直接一句「这不还是补丁吗」。真正的解法是给 mill 出一张
`a3` 无龛墙面的 `_base.png`（或让美术把龛画在另一张图层上），而 `assets/**` 在本任务里是禁区，
所以我没有越界，只把这个缺口摆在这里。

次要风险：`mill_a2` 的家具列表在收集账桌后会多出它自己那件暗龛（同族证据键的既有规格，
`niche_hidden_check` 本来就是这么定的），如果用户以为是这次改坏了，需要 lead 一句话说明。

---

## 没做的事（明确边界）

- 没改 `lab/_greybox_baseline.txt`（door_check 的唯一红就是这个指纹，等 lead 换值）。
- 没把 `solid_rects` 的烘焙缺口（`frame_data.gd:58`）补上 —— 禁用文件，且对玩法无影响。
- `_mdtest/camera_settle_check.gd` 被另一个 agent 删了、`scripts/camera_rig.gd` 有未提交改动，
  都不是我的；我没有碰 camera 相关任何接口（`roofless_check.gd` 不调用任何 camera 方法）。
- 截图只给了屋里/贴地视角，**没有给「屋外带屋顶」的合拢态**：屋檐会把西墙挡掉大半，
  看不出那 4 格的差别，给了反而误导。