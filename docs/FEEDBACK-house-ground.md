# 反馈：房屋草皮/地面还是草稿色块（2026-11-29）

> 用户原话：「房屋草皮的贴图用的还是之前草稿时候的，现在需要换成实际正式版的贴图，如果没有就去生成一下」

## 结论

房屋**室内地面**与**院子草皮**不再走「纯色块 / base 图里的草稿平涂草」，改成正式瓦平铺：

| 层 | 以前 | 现在 |
| --- | --- | --- |
| 室内房间地面 | `ROOM_COLORS` 纯色块，或 base 图里的平涂地板 | 新造 32×32 地板瓦 `floor_aX.png`，世界坐标相位平铺，乘 `FLOOR_DARKEN = 0.86` 压暗 |
| 院子草皮 | base 图里 `_gen_shells.py` 的平涂草 + 稀疏点（就是用户说的「草稿色块」） | **复用当年那张** `ground_aX_tiles` 平铺，与地图草地同瓦、同相位、无缝 |

base 图本身**一张没改**（不在白名单里，而且 19 栋房都靠它出墙/门/院墙）。
做法是「叠加」：`_draw_house_base()` 贴完 base 图之后，再补一层地面瓦，只盖地面格。

## 新瓦（`lab/_mk_floor.py` 生成）

| 帧 | 画面 | 色数 | 主色 |
| --- | --- | --- | --- |
| a1_1926 | 夯土（最旧、偏暗） | 7 | `#967c5a` |
| a2_1951 | 夯土 | 7 | 同族，`tone=-1` |
| a3_1976 | 夯土（略新、偏亮） | 7 | 同族，`tone=+2` |
| a4_2001 | 水泥（冷灰 + 沙眼 + 水渍 + 细裂纹） | 7 | `#989894` |
| a5_2026 | 水磨石（冷灰 + 白/深骨料斑点） | 5 | `#aaaaa3` |

生成规则与仓库里已有的地面瓦口径对齐：32×32、可无缝平铺（首末行/列逐像素相同）、
色数 ≤8、无渐变、整数光栅（不做浮点图形再光栅化）。
`clumps()` 画 2..5px 正交团块 + 1px 斑点，**不用**值噪声/Bayer：
32px 的瓦上一旦有连续噪声或周期性抖动，平铺后就是「迷彩斑」和「斜格子阵」——这是本次返工两轮的原因。

## 接线

- `scripts/asset_draw.gd`：新增 `const FLOOR_FILES`（frame_id → png）+ `static func floor_tex(frame_id)`，
  与 `ground_tex` 同一条 `load_asset` 路径；缺图返回 null（降级）。
- `scripts/world_view.gd`：
  - `const FLOOR_DARKEN := 0.86`（屋内比屋外暗一档；只乘地板瓦，院子草皮不动）。
  - `static func _ground_spans(sid, data, hpos)`：房基逐格分类 → 合并成横段 `Rect2`。
    `floor` = grid 是 `.`（真室内）**且**落在 `color_key` 非 `yard`/`field` 的房间矩形里
    （排掉天井/操场）；`yard` = base 图像素判定为草皮（`_cell_is_grass` 取格中心 7×7 众数色比对
    `PAL["grass"][1] = #74843f`），无图时退回 `grid` 的 `' '`。
  - `_draw_house_ground()`：`draw_texture_rect(gtex/ftex, Rect2段, tile=true, 调制色)`。
    段起点都是 32 的整数倍 ⇒ `tile=true` 的铺贴原点 = 世界格原点，与地图草地同相位，房间接缝不会错位。
  - base 图路径与「缺图回色块」的降级路径**都**补这一层。

## 五个坑（都会复发，别踩第二次）

1. **前景墙带会把地面瓦盖回草稿色。** `_draw_art_wall_strips()` 为深度排序要在前景重贴墙带，
   它一条带是 64 高（本格 + 上方一格）。院子/天井那种「几何上是墙、画面上是草」的格子，
   base 图里本来就是草 ⇒ 重贴把刚铺的草瓦换回了草稿平涂草。沈家天井四周**一圈**就是这么来的。
   修法：`_ground_spans` 额外返回逐格集合 `fl`/`yd`，墙带逐格定档 ——
   `2`=整条 64 高、`1`=只贴本格 32 高（上方那格是地面瓦）、`0`=跳过（本格本身就是地面瓦）。
2. **坐标空间搞错会「看起来像别的问题」。** `wall_render_cells` 给的是**房基局部格**（lot 0 起），
   地面掩码用的是**世界格**。比对前必须加回世界原点 `hpos / 32`（**不是** `lot[0]`，那是数据里的 0 起算量）。
   搞错时症状是「有的边修好了、有的边没修」——因为局部/世界格在数值重叠区偶尔会偶然命中。
3. **新 png 要先 import 一遍**，否则 `ResourceLoader.exists()` 是 false、`floor_tex` 返回 null
   （而 `Image.load_from_file` 照样能读，容易误判成代码错）：
   `godot --headless --path . --import`。
4. **天井/操场不算室内**：它们是 `color_key = yard/field` 的房间矩形，铺室内地板会把露天院子变成室内地面。
5. **泥地院子不铺草**：`market/school/lu` 等的 yard 配色是 dirt（`_gen_shells.py` STYLE 表），
   本次只认「草色」像素 ⇒ 这些院子仍是 base 图的泥地 + 点，没有被换成瓦。
   而 a5 那年的 `ground_a5_tiles` 本身是灰色广场瓦 —— 2026 的院子/天井平铺出来是**铺装**而不是草地，
   这是「复用当年那张瓦」这条要求的必然结果（不是错位）。

## 门禁（原始输出）

```
$ cmd /c "lab\_run.cmd lab\_xhg_greybox_check.txt --path . -s res://_mdtest/greybox_check.gd"
REACH_OK=true
REACH_MAP={ "standable": 9665, "to_a5": 8177, "blocked_at_step": [145, 155, 793, 395], "band_total": 240, "band_full": 240, "band_ratio": "100%", "ratio": "85%" }

$ ... scene_bake_check.gd
SCENE_BAKE_CHECK_DONE fails=0 checks=3064

$ ... asset_draw_check.gd
ASSET_DRAW_CHECK_DONE fails=0

$ ... npc_check.gd
NPC_CHECK_DONE fails=0

$ ... sort_check.gd
SORT_CHECK_DONE fails=0

$ ... phasing_check.gd
PHASING_CHECK_DONE fails=0 warns=0

$ ... floor_tex_check.gd        （新建，47 项 PASS / 0 FAIL）
PASS a1_1926 size 32x32
PASS a1_1926 seamless L/R maxdiff=0
PASS a1_1926 seamless T/B maxdiff=0
PASS a1_1926 colors=7 (<=8)
PASS a1_1926 AssetDraw.floor_tex != null
...（a2/a3/a4 同形，colors=7；a5 colors=5）
PASS shen_a4 floor_cells=671 yard_cells=325 spans=103+78
PASS shen_a4 courtyard cells tiled 81/81
PASS school floor_cells=544 yard_cells=0 spans=48+0
FLOOR_TEX_DONE fails=0

$ ... house_art_check.gd        （顺带跑，防墙带改动动到美术像素）
HOUSE_ART_CHECK_DONE checks=99 fails=0

$ ... interior_check.gd
RESULT: ALL PASS
```

`greybox_check` 的 `standable=9665 / to_a5=8177 / blocked_at_step=[145,155,793,395]` 与基线**逐位相同**。

## 截图（1280×720，实机 `main.tscn`）

- `lab/_shots/floor_school_a5.png`（2026 学校室内，水磨石）
- `lab/_shots/floor_shen_a4.png`（2001 沈家室内 + 天井，水泥 / 草皮）

脚本 `lab/_floor_shot.gd`（镜头**跟玩家**走：`CameraRig.set_target()` 每帧被覆盖，
所以「看哪儿」是把 `char_pos` 放过去；屋里才让出屋顶）。`FLOOR_SHOT_QA=1` 另外补拍
`qa_shen_a1/a2/a3`、`qa_toyshop_a5` 供自查。

## 自认最丑三处

1. **a5 水磨石的白骨料有 32px 节奏**：32×32 里 4~5 个 2×2 亮斑，盯久了能看出格子在重复。
   要压掉只能减少亮斑数量或降对比，但会让「水磨石」读不出来 —— 现在是折中。
2. **a4 水泥那条细裂纹平铺后是固定斜纹**：长度已收到 6~10px、色差 ≤8，远看还行，
   近看仍能看出每 32px 一道。裂纹这类「高辨识度特征」本质上不适合 32px 平铺。
3. **院子与外面草地同瓦同相位 ⇒ 宅院边界消失**：1926/1951/1976 的沈家，lot 边界上只有 base 图的
   浅色院墙脚线，草地从院内直接连到院外。想留住「院感」得给 lot 加一圈踏踩土/篱笆，那是另一个活。

## 没做的

- 泥地院子（market / school / lu / mill / zhou 等）没换瓦：当年那张 ground 瓦是石板/水泥，铺上去会把泥地变砖地。
- `market` 的 a4/a5 同一批院子草地没拍截图（只跑了开关）。
- base 图本身仍是草稿平涂草：本次靠叠加盖住，等美术正式重出 base 图时应把这层叠加拆掉（届时 `_cell_is_grass` 的像素判定会失效，记得一起改）。