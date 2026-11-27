# FEEDBACK · N2 NPC 落地（执行反馈）

- 执行者：n2-npc（子会话）／日期：2026-11-27
- 依据：`docs/PROMPT-npc-exec.md`（+ 2026-11-27 总策划口头更正：`a2_1951` 是 4 个 NPC，全表 12 条）
- 结论：**G1–G6 全绿**（`npc_check` fails=0 / `sort_check` fails=0 / `asset_draw_check` fails=0 / `greybox_check` 基线数字一个没变 / `scene_bake_check` fails=0）。NPC 进前景层 y-sort，被房屋正确遮挡；**不参与碰撞**（`frame_data.gd` 一行未动）。
- 本文件随该 commit 一起提交；commit hash 见 `git log -1 --format=%H`。

## 1. 交付物

| 文件 | 状态 | 说明 |
|---|---|---|
| `data/npc.json` | 新建（17 行） | 12 条站位，一条一行；**由脚本生成，勿手改** |
| `scripts/npc.gd` | 新建（81 行） | 纯数据层：`load_all()` / `ids()`，坏数据 push_warning 后跳过 |
| `scripts/world_view.gd` | 改 4 处（+66 / −0，1009→1075 行） | 见 §3 |
| `_mdtest/npc_check.gd` | 新建（221 行） | 门禁 G1 / G2 + 附加 G2b（玩家↔NPC 双向遮挡） |
| `lab/_npc_place.py` | 新建（382 行） | §4.4 确定性求解器；默认 dry-run，`--write` 才落盘 |
| `docs/FEEDBACK-npc-exec.md` | 新建（218 行） | 本文件 |

`data/frames.json`、`scripts/main.gd`、`scripts/frame_data.gd`、`scripts/house_shape.gd`：**`git status` 里没有任何改动**。

## 2. 站位表（`lab/_npc_place.py` 生成）

```
NPC_PLACE frames=5 npcs=12 problems=0

frame     id  pos(px)        pos(格)      facing k   house
a1_1926   w1  (2208, 1216)   (69, 38)    right  -3  lu_house
a1_1926   w2  (2304, 1216)   (72, 38)    left   0   lu_house
a2_1951   w1  (2208, 1216)   (69, 38)    right  -3  lu_a2
a2_1951   w2  (2304, 1216)   (72, 38)    left   0   lu_a2
a2_1951   m1  (1120, 960)    (35, 30)    right  -3  mill_a2
a2_1951   m2  (1216, 960)    (38, 30)    left   0   mill_a2
a3_1976   w1  (2208, 1216)   (69, 38)    right  -3  lu_a3
a3_1976   w2  (2304, 1216)   (72, 38)    left   0   lu_a3
a4_2001   m1  (2048, 1248)   (64, 39)    right  -3  market
a4_2001   m2  (2144, 1248)   (67, 39)    left   0   market
a5_2026   w3  (2048, 1248)   (64, 39)    right  -3  market
a5_2026   m3  (2144, 1248)   (67, 39)    left   0   market
```

| 帧 | 人物 | 格坐标 | 像素 | 站位（哪栋房前） | facing |
|---|---|---|---|---|---|
| a1_1926 | w1 | (69, 38) | (2208,1216) | 陆家（lu_house）南侧，k=−3 | right |
| a1_1926 | w2 | (72, 38) | (2304,1216) | 陆家（lu_house）南侧，k=0 | left |
| a2_1951 | w1 | (69, 38) | (2208,1216) | 陆家（lu_a2）南侧，k=−3 | right |
| a2_1951 | w2 | (72, 38) | (2304,1216) | 陆家（lu_a2）南侧，k=0 | left |
| a2_1951 | m1 | (35, 30) | (1120,960) | 磨坊（mill_a2）南侧，k=−3 | right |
| a2_1951 | m2 | (38, 30) | (1216,960) | 磨坊（mill_a2）南侧，k=0 | left |
| a3_1976 | w1 | (69, 38) | (2208,1216) | 陆家（lu_a3）南侧，k=−3 | right |
| a3_1976 | w2 | (72, 38) | (2304,1216) | 陆家（lu_a3）南侧，k=0 | left |
| a4_2001 | m1 | (64, 39) | (2048,1248) | 超市（market，2001 工地）南侧，k=−3 | right |
| a4_2001 | m2 | (67, 39) | (2144,1248) | 超市（market，2001 工地）南侧，k=0 | left |
| a5_2026 | w3 | (64, 39) | (2048,1248) | 超市（market）南侧，k=−3 | right |
| a5_2026 | m3 | (67, 39) | (2144,1248) | 超市（market）南侧，k=0 | left |

### 求解口径（逐条对应 §4.4，脚本可复算）

1. 候选 = 每栋 `type=="house"` 的 `(hx + k*32, hy + 房屋高 + 32)`，k ∈ [−3,−2,−1,0,1,2,3]（**升序**）。
   「房屋高」= **lot 格高** `(y1−y0+1)*32` ⇒ 候选行 = lot 南边界再往南 1 格。
   口径依据：`docs/PROMPT-l11-world-rebuild-exec.md:449` 的项目惯例「lot 高 ⇒ 南沿 = pos.y + lot 高」，且 `greybox_check.gd` 的 `HOUSE_MAP` 里 `size` 就是 lot 尺寸。**这条口径是本次最大的不确定点，见 §5-1。**
2. 半径 14 的圆与任意 solid:true 的 rect / polygon / circle 相交 → 丢（polygon 按 `frame_data.gd` 同口径 16px 扫描线切矩形再判）。
3. 落在 road:true 的 rect 内 → 丢（不挡主路）。
4. 与任意 hotspot（口径同 `FrameData.hotspots`：frames.json 手写 + 房屋 clue 家具中心）距离 < 64 → 丢。
5. 与该帧已选点距离 < 96 → 丢（第 3、4 个点同样适用）。
6. 按 (房屋 id 字典序, k) 取前 N 条（N = 该帧人数）。

淘汰明细（证明不是「碰巧没被挡」）：

```
  a2_1951 lu_a2     k=+1 pos=(2336,1216) DROP:near_npc
  a2_1951 lu_a2     k=+2 pos=(2368,1216) DROP:near_npc
  a2_1951 lu_a2     k=+3 pos=(2400,1216) DROP:road
  a2_1951 mill_a2   k=-3 pos=(1120,960) KEEP
  a2_1951 mill_a2   k=+0 pos=(1216,960) KEEP
```

即：**`lu_a2` 前只有 2 个合法位**（第 3 个被主路挡掉），所以 1951 的第 3、4 人按 §4.4 的字典序自动落到下一栋 `mill_a2` 前。**没有放宽任何过滤条件**（§4.4 也没规定 4 人要站在同一栋房前）。

## 3. 代码改动

`scripts/world_view.gd` 只动 §4.3 的四处（`git diff --numstat`：`66  0  scripts/world_view.gd`）：

1. `:46` 后 `const NpcData = preload("res://scripts/npc.gd")`。
2. 成员区 `var _npcs_by_frame := {}`（帧 id → 数组）；`_ready()` 里 `for np in NpcData.load_all()` 按 `frame` 分桶。
3. `_collect_front()` **在 `sort_custom` 之前**追加 NPC 条目：`"sort_y": np_p.y + 14.0 * 0.7`（与玩家完全同一个脚线口径，无额外偏移 ⇒ 不破 `:451` 红线）。
4. `_draw_entry()` 的 match 加 `"npc": _draw_npc(...)`；文件末尾新增 `_draw_npc()`：有 `res://assets/npc/<id>.png` 就 `draw_texture_rect_region` 到 `Rect2(p.x-16, p.y-32, 32, 32)`（facing=="right" 用 `draw_set_transform` 镜像，画完立即复位），否则画占位色块（身体 `Rect2(p.x-8, p.y-22, 16, 22)` + 头 `circle(p+(0,-26), 7)` + 1px 深色描边），六色按 §4.5 的表，颜色一律过 `_shade()`。

**为什么碰撞一定没被掺进来：** NPC 只在 `world_view.gd`（纯绘制）里出现，`frame_data.gd` 的 `solid_rects` 仍只由 `frames.json` 的 shapes 生成；`main.gd` 的 `is_free()` 不认识 NPC。G5 的 solids / standable / to_a5 / blocked_at_step **逐项未变**即为证据。

## 4. 门禁原始输出（照抄）

### G1 + G2（`_mdtest/npc_check.gd`，`NPC_CHECK_DONE fails=0`，exit=0）

```
PASS npc.json entries == 12 (got 12)
PASS six distinct ids present (got 6)
PASS id used: w1
PASS id used: w2
PASS id used: m1
PASS id used: m2
PASS id used: w3
PASS id used: m3
-- G1 placement --
PASS G1 a1_1926 npc count == 2 (got 2)
PASS G1 a1_1926 all pos are multiples of 32
PASS G1 a1_1926 no npc overlaps any solid_rect
PASS G1 a1_1926 facing in {left,right}
PASS G2 a1_1926 npc entries in front layer == 2 (got 2)
PASS G2 a1_1926 npc sort_y == pos.y + 14*0.7
PASS G2 a1_1926 at least one npc with sort_y < max walls sort_y (occludable=2)
PASS G2 a1_1926 sort_y monotonic after inserting npc
  G2DATA a1_1926 npcs=2 walls_min=448.0 walls_max=1760.0 occludable=2
PASS G1 a2_1951 npc count == 4 (got 4)
PASS G1 a2_1951 all pos are multiples of 32
PASS G1 a2_1951 no npc overlaps any solid_rect
PASS G1 a2_1951 facing in {left,right}
PASS G2 a2_1951 npc entries in front layer == 4 (got 4)
PASS G2 a2_1951 npc sort_y == pos.y + 14*0.7
PASS G2 a2_1951 at least one npc with sort_y < max walls sort_y (occludable=4)
PASS G2 a2_1951 sort_y monotonic after inserting npc
  G2DATA a2_1951 npcs=4 walls_min=448.0 walls_max=1760.0 occludable=4
PASS G1 a3_1976 npc count == 2 (got 2)
PASS G1 a3_1976 all pos are multiples of 32
PASS G1 a3_1976 no npc overlaps any solid_rect
PASS G1 a3_1976 facing in {left,right}
PASS G2 a3_1976 npc entries in front layer == 2 (got 2)
PASS G2 a3_1976 npc sort_y == pos.y + 14*0.7
PASS G2 a3_1976 at least one npc with sort_y < max walls sort_y (occludable=2)
PASS G2 a3_1976 sort_y monotonic after inserting npc
  G2DATA a3_1976 npcs=2 walls_min=448.0 walls_max=1760.0 occludable=2
PASS G1 a4_2001 npc count == 2 (got 2)
PASS G1 a4_2001 all pos are multiples of 32
PASS G1 a4_2001 no npc overlaps any solid_rect
PASS G1 a4_2001 facing in {left,right}
PASS G2 a4_2001 npc entries in front layer == 2 (got 2)
PASS G2 a4_2001 npc sort_y == pos.y + 14*0.7
PASS G2 a4_2001 at least one npc with sort_y < max walls sort_y (occludable=2)
PASS G2 a4_2001 sort_y monotonic after inserting npc
  G2DATA a4_2001 npcs=2 walls_min=352.0 walls_max=2272.0 occludable=2
PASS G1 a5_2026 npc count == 2 (got 2)
PASS G1 a5_2026 all pos are multiples of 32
PASS G1 a5_2026 no npc overlaps any solid_rect
PASS G1 a5_2026 facing in {left,right}
PASS G2 a5_2026 npc entries in front layer == 2 (got 2)
PASS G2 a5_2026 npc sort_y == pos.y + 14*0.7
PASS G2 a5_2026 at least one npc with sort_y < max walls sort_y (occludable=2)
PASS G2 a5_2026 sort_y monotonic after inserting npc
  G2DATA a5_2026 npcs=2 walls_min=352.0 walls_max=2880.0 occludable=2
PASS G2 all 5 frames have an occludable npc (got 5)
-- G2b player vs npc depth --
PASS G2b player north of npc -> npc drawn after player (npc=84 player=83)
PASS G2b player south of npc -> player drawn after npc (npc=83 player=85)
NPC_CHECK_DONE fails=0
```

### G3 `_mdtest/sort_check.gd`

```
SORT_CHECK_DONE fails=0
```

### G4 `_mdtest/asset_draw_check.gd`

```
ASSET_DRAW_CHECK_DONE fails=0
```

### G5 `_mdtest/greybox_check.gd`

```
FRAME[0] a1_1926 year=1926 solids=238 hotspots=10
FRAME[1] a2_1951 year=1951 solids=299 hotspots=11
FRAME[2] a3_1976 year=1976 solids=379 hotspots=13
FRAME[3] a4_2001 year=2001 solids=649 hotspots=12
FRAME[4] a5_2026 year=2026 solids=834 hotspots=8
REACH_MAP={ "standable": 15101, "to_a5": 13613, "blocked_at_step": [145, 155, 793, 395], "band_total": 288, "band_full": 288, "band_ratio": "100%", "ratio": "90%" }
UNEXPLAINED_BLOCKS=0
REACH_OK=true (期望 true：卡点全部可解释)
```

逐项对照任务书 §5 的 G5 基线：`solids=238/299/379/649/834` ✅、`standable=15101` ✅、`to_a5=13613` ✅、`blocked_at_step=[145,155,793,395]` ✅、`UNEXPLAINED_BLOCKS=0` ✅、`REACH_OK=true` ✅ —— **一个数字都没动**。

### G6 `_mdtest/scene_bake_check.gd`

```
SCENE_BAKE_CHECK_DONE fails=0 checks=3046
```

### 附加：整场 headless 启动（240 帧）

```
（无 SCRIPT ERROR、无 NpcData 警告；exit=0）
```

## 5. 不确定点（逐条，**我没有自己拍板**）

1. **「房屋高」到底取哪个高？** 我取的是 **lot 格高**（`(y1−y0+1)*32`），所以 a1–a3 的 NPC 在 y=1216（格 38）。
   若按 **wings 高**（陆家 wings 11 行）算，候选行 = hy+11*32+32 = **1152（格 36）**，整组北移 2 格；A4/A5 的 shen_* / market wings 与 lot 差 4~6 行，位移更大。
   依据支持 lot 口径（`PROMPT-l11-world-rebuild-exec.md:449` 的「lot 高 ⇒ 南沿」惯例 + greybox `HOUSE_MAP.size` = lot 尺寸），但请总策划一句话确认，确认后我只改 `house_height()` 一处并重跑脚本 + 全部门禁。
2. **1951 帧的 4 个人分在两栋房前**（W1/W2 在陆家、M1/M2 在磨坊）。这是 §4.4「按字典序取前 N 条」+「lu_a2 前只有 2 个合法位（第 3 位被主路挡）」的必然结果；我**没有放宽**任何过滤去凑同一栋房。
   若剧情要求「1951 两队人都在陆家前」，需要改规则（例如允许 k 越过 ±3、或允许 <96 间距），请拍板。
3. **facing 规则任务书未定义**，我按「成对相对而立」定：同组甲朝乙、乙朝甲（4 人时按选取顺序两两配对；同 x 兜底 left）。若要「全部朝南/朝镜头」，改 `facings_of()` 一处即可。
4. **hotspot 过滤口径**取了「frames.json 手写 + 房屋 clue 家具中心」（= `FrameData.hotspots` 的口径）。本轮它没有淘汰任何首选位（首选位都是 solid/road/near_npc 决定的），所以换成「只算手写 hotspot」结果不变 —— 但口径本身仍请确认。
5. **a4_2001 与 a5_2026 的 NPC 坐标完全相同**（market 在 2001/2026 同址同 lot，字典序第一位永远是 market）⇒ 推时间时人「原地不动」。§4.4 没有「按年代错开」的规则，我没有擅自加。若希望 2026 的人站在别处，需要补规则。
6. **G2 的「被房屋遮挡」是弱判定**：NPC 站在自家房子**南**侧，盖住它的其实是更南边那栋房子的墙行（a1–a3 的 `walls_max=1760` = 周家那排），不是它自己那栋的南墙。任务书 §5 G2 就是这么定义的，我按定义实现；若要求「被自己那栋的南墙挡住」，站位得挪进屋/挪到北侧，与 §4.4「站南侧」直接冲突。
7. **真图分支没做过视觉验证**：`assets/npc/` 目前不存在，真图分支（`draw_texture_rect_region` + `draw_set_transform` 水平镜像）只验证了「不报错、走不到」，**没有用真图眼看一次**。真图到位后需要在有窗口的环境再验一次翻转是否正确（镜像在 headless 下看不出来）。
8. **玩家可以与 NPC 重叠（穿模）**：任务书要求「不参与碰撞」，所以 `frame_data.gd` 一行未动，玩家能走到 NPC 身上。若后续想要「可穿过」，这是既定行为；若想要「可穿过但显示虚化」，那是新需求。
9. **`data/npc.json` 的 `_note` 里写了「坐标由 lab/_npc_place.py 生成，勿手改」**：如果以后有人手改 json，脚本重跑会覆盖。是否需要一条「json 与脚本输出不一致就报错」的门禁，请定。

## 6. 复跑方法

```
python lab/_npc_place.py            # 只打印求解过程与站位表（不写盘）
python lab/_npc_place.py --write    # 写 data/npc.json
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/npc_check.gd > lab\_out_npc_check.txt 2>&1"
```

（`sort_check` / `asset_draw_check` / `greybox_check` / `scene_bake_check` 同样姿势，只换 `-s` 后面的脚本名。）
