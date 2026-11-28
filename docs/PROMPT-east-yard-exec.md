# 任务书 · 东街三个院子（V7）

> 派单人：lead。目标：把「东街三栋连排空房」改成**三个独立院子**，保持东街仍然是封死的空气墙。
> 上一版（v6 `4462088`）为了封住东街，把三间房做成连排无缝门面；用户 m04438 否掉：
> 「为什么现在还是三栋房子连栋在一起？这符合空气墙装饰房的定义吗」。

## 0. 铁律

1. **五帧的实心格必须逐格一致**（用户 m03633 的硬要求：站在空气墙里切时间不能卡墙）。
2. 只许改白名单文件，不许 push，不许 `git add -A`。
3. 改完 `data/frames.json` 必须重烘五帧 tscn。
4. **判"能不能过"用引擎口径**：`lab/_dump_solids.gd` 导出的 `fr.solid_rects` **不含宅基地 lot**，
   必须另外把每座房屋 lot 包围盒外扩 2 格算进去（v6 就是靠这个修的左上角侵占）。

## 1. 现状（v6 之后）

- 东街三间空房 id `empty_e1/e2/e3`，位置 `gx97/111/125, gy40`（格，32px/格）。
- **它们没有任何美术**：`scripts/world_view.gd:680 const FAMILY` 里没有这三个 id ⇒ `_house_tex()` 返回 null ⇒ 渲染成纯色方块。
- 全项目可用房屋族（实测）：`lu`(a1/a2/a3)、`mill`(a1/a2/a3)、`shen`(a1..a5)、`zhou`(a1..a4)、
  `market`(a4)、`zheng`(a4)、`school`(a5)、`toyshop`(a5)。**2026 没有 zhou/lu。**

## 2. 目标形态

把一条 3 间连排切成 **3 个独立院子**，每个院子 = 一圈院墙 + 里面一间房（或空院），
门都建在南墙上、**钉死（不可进）**。院子之间留 2~3 格草地，用院墙把缝堵住 ⇒ 东街仍然封死。

房子按年代换族（**不新增美术**，全部复用现有族，且同一帧三个院子不重复）：

| 帧 | 院1 | 院2 | 院3 |
|---|---|---|---|
| a1_1926 / a2_1951 / a3_1976 | `lu` | `mill` | `zhou` |
| a4_2001 | `zhou` | `zheng` | `market` |
| a5_2026 | `school` | `toyshop` | **空院**（只有院墙 + 钉死的门，无房） |

## 3. 实现

1. `data/frames.json`：把 `empty_e1/e2/e3` 三个 rect 换成按上表的 house 记录（沿用现有 house 记录格式，
   参考同帧其它房子的字段），再加 `label:"院墙"` 的 rect 组成院墙。院墙 1 格厚，`solid:true`。
   - 院子外框建议 14 格宽 × 9 格高（与现有房屋尺度一致），三院之间留 2 格草 + 院墙填缝。
   - 每院南墙正中留 1 格"门"：`label:"院门"`、`solid:true`（钉死），渲染成木板门。
2. `scripts/world_view.gd`：
   - 加 `"院墙"` → `assets/village/scene/wall_courtyard.png`（已由 lead 生成，32×32，1 格 1 瓦）；
   - 加 `"院门"` → 一个木板门小瓦（可复用 `assets/village/scene/door_*.png` 若存在，否则用院墙瓦叠一条深色竖条）。
   - **不要把新 id 塞进 `FAMILY` 之外的新机制**，走现有 `_house_tex()` / `_prop_tex()` 分支。
3. `tools/bake_world_scene.gd` / `scripts/world_scene_spec.gd`：新 label 要能在烘焙里出瓦（
   `classify()` 加 `"院墙"`、`"院门"` 两档，照 `"崖"` 的写法）。

## 4. 门禁（全部要你自己跑，并把原始输出贴进反馈）

- **G1 五帧实心逐格一致**：`lab/_v6_verify_ring.py` 那套（或等价脚本）跑出 `FAILS 0`，含 `BORDER_LEAKS=0`。
- **G2 东街仍然封死**：从街口向西/北/东各推 200 格不越界；`through=0`。
- **G3 左上角/所有房屋 lot+2 不被侵占**：`NEWSOLID ∩ (lot+2) = 0`。
- **G4 六个回归**：`greybox`(`REACH_OK=true`)、`scene_bake`(`fails=0`)、`phasing`(`0/0`)、`npc`(`0`)、
  `sort`(`0`)、`hearsay`(`0/0`)。**greybox 的 standable/to_a5 允许变，但必须在反馈里写明新旧值**
  （v6 是 `standable=10031`、`to_a5=8543`）。
- **G5 截图**：`lab/_shots/v7_east_a1.png`（1926 东街）、`v7_east_a5.png`（2026 东街）、`v7_east_zoom.png`（6× 特写）。
- **G6** 顶视图重画：`lab/_map_render2.py` 或 `lab/_map_label.py` 跑五帧，交 `lab/_shots/labeled_aX_*.png`。

## 5. 白名单

- `data/frames.json`
- `scenes/world/world_a1_1926.tscn` … `world_a5_2026.tscn`（重烘产生）
- `scripts/world_view.gd`（只加「院墙/院门」渲染分支）
- `scripts/asset_draw.gd`（只加两张瓦的常量）
- `tools/bake_world_scene.gd`、`scripts/world_scene_spec.gd`（只加 classify 两档）
- 新建：`lab/_v7_*.py`、`docs/FEEDBACK-east-yard-v7.md`

**禁碰**：`scripts/main.gd`、`scripts/hearsay.gd`、`scripts/camera_rig.gd`、`assets/npc/**`、`assets/audio/**`、`docs/story.md`。

## 6. 反馈

`docs/FEEDBACK-east-yard-v7.md`：改了什么（逐帧逐 shape id）、G1–G6 原始输出、自认为还丑的地方、
以及「用户下一轮最可能否掉的三个点」。