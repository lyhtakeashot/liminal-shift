# FEEDBACK · 院门可达（round3 §B）

日期：2026-11-30 · 执行：yard-gate 子代理
任务书：`docs/PROMPT-round3-exec.md` §B

## 0. 一句话结论

`shen_a5`（2026 帧唯一的四合院）在数据里**一个字面的入口都没有**（`gate=[] doors=[]`），所以院外一格都进不去，用户看到的「门好像都被封上了」是数据的直接结果，不是碰撞或渲染 bug。
修复只在 `_ref/houses/houses_data.json` 里补了两格：`gate: [[29,33]]`（院门，开在南外墙）+ `doors: [[26,24]]`（门房通往内院的那道门）。两格都是照抄 2001 帧 `shen_a4` 的同一门位，且都不在 `shen_a5` 的 `demolished` 格里。
修复后新测试 `_mdtest/yard_entry_check.gd` 从 3 红转全绿，六套既有回归无一项回退。

> ⚠️ 但有一个必须由美术/策划拍板的遗留问题：**这扇门在画面上看不见**，因为 `shen/a5_base.png` 是一张把墙和门窗都画在图里的美术图，而那张图本身是「封门」态。详见 §7.1。

## 1. 问题定位（为什么是 shen_a5）

| 帧 | 四合院 | `gate` | `doors`（'D'） | 室内 '.' 从院外可达 | 判定 |
|---|---|---|---|---|---|
| a1_1926 | shen_a1 | 1 格 | 3 | 部分 | 通 |
| a2_1951 | shen_a2 | 1 格 | 6 | 部分 | 通 |
| a3_1976 | shen_a3 | 1 格 | 10 | 部分 | 通 |
| a4_2001 | shen_a4 | 1 格 | 12 | 453 / 673 | 通 |
| **a5_2026** | **shen_a5** | **0 格** | **0** | **0 / 673** | **断** |

`shen_a5` 与 `shen_a4` 的**几何逐格相同**（去掉 D/G 后 diff = 0 格，`demolished` 同为 32 格、wings/partitions 相同、家具各 76 件），差别只在 a4 有 1 个院门 + 12 个门洞，而 a5 两个字段都被清空——这是 `docs/FEEDBACK-a5-v5-exec.md:54` 有意为之的「封门祖宅」设定（`name` 也写着「祖宅 · 封门」）。

几何上还有一个硬约束，决定了「只补一样东西」是不可能的：

- 四合院四周是环形房屋，中庭 `' '` 与院外之间**唯一**的通路是「院门 → 门房 → 垂花门/穿堂」；
- a5 现有 12 个门洞位置**全在内墙**（a4 的同一批格），只补 `doors` 不动外墙 ⇒ 院外仍然进不去；
- 只有院门能开在外墙上。所以必须 `gate` + `doors` 同时补一格，这不是任务书「二选一」的字面冲突，是几何决定的（且新测试 Y2 硬要求「至少一个 'D' 可达」）。

## 2. 新工具 `_mdtest/yard_entry_check.gd`

`door_walk_check` 只验「门洞格本身能不能站」，不验「院外能不能走进来」，也完全不看 `gate`（`gate` 只是色块，被 `solid_rects` 跳过，历史上从没被断言过）。新测试补的正是这一段：

- 覆盖：5 帧 × 4 栋 = 20 个 house 实例 / 19 个 distinct id（`market` 在 a4、a5 各一次）。
- 碰撞口径与玩家**完全一致**，不是格心点：
  - 站立判定 = `Timeline.solid_free(格心)` = `FrameData.is_free` && `furniture_free`；
  - `is_free` 用的是 `FrameData.CHAR_RADIUS = 11.0` 的 22×22 探针（`scripts/frame_data.gd:17`），即玩家真实占位方框；
  - `furniture_free` 与 `scripts/timeline.gd` 同一公式（家具 rect 内缩 `FURN_INSET = 4.0` 后与 22×22 探针求交，并按玩家中心是否落在该栋 lot 内粗筛）。
- 方法：每帧先把全图 150×112 = 16800 个世界格的可站性缓存成字典（`tl.solid_free` 约 40µs/次，一帧 0.45–1.1s，整轮 5–8s），然后**每栋**从「lot 外 1 格环」里的可站格做多源 4 邻 BFS。
- 断言：
  - **Y0** 数据自检：22 栋定义里凡是填了 `rooms` 或 `furniture` 的，必须声明 `gate` 或 `doors`（空壳 `empty_e1–e3` 自动豁免）——防的是「下一栋悄悄被封门」；
  - **Y1** 每个 `gate` 格必须可站且可达（`gate` 为空则 SKIP，不红）；
  - **Y2** 至少一个 `'D'` 门洞可达（一个 `'D'` 都没有直接红）；
  - **Y3** 至少一个室内 `'.'` 格可达。
- 诊断（走不通时打印阻断坐标 + 原因）：
  - `_why()` 把阻挡分类成「墙格（<house id> 的墙）」/「家具「<描述>」（<house id>）」/「世界边界外」/「其他阻挡矩形」；
  - 目标格可站但不可达时，从「目标所在连通块」和「院外可达块」里取曼哈顿最近的一对格，用 Bresenham 连线报**第一处不可站格**，并给出它的四邻通堵；
  - Y3 的诊断目标会先挑一个**可站**的 '.' 格，避免误报「被床压住的地板格」。
- 末行：`YARD_ENTRY_DONE fails=<n> checks=<m> frames=5 houses=20 gates=<g> doors=<d>`
  - 修复前：`YARD_ENTRY_DONE fails=3 checks=60 frames=5 houses=20 gates=31 doors=72`
  - 修复后：`YARD_ENTRY_DONE fails=0 checks=61 frames=5 houses=20 gates=32 doors=73`
  - 计数口径与 `door_walk_check` 对齐：`31 + 72 = 103` = 它基线里的 `doors=103`（D + G 合计）。
  - 修复前那 3 条红项（保留作回归样本）：
    ```
    FAIL Y0 楼栋数据：shen_a5(gate=0 doors=0 rooms=18 furn=76 placed=yes)
    FAIL Y2 a5_2026/shen_a5 门洞 'D' 0 个
    FAIL Y3 a5_2026/shen_a5 室内 '.' 673 格 / 可达 0 格
          卡在 (19,15) 原因=墙格（shen_a5 的墙）四邻[右堵左堵下通上通]（可达格 (19,14) ↔ 目标块 (19,16)）
    ```

## 3. 数据改动（`_ref/houses/houses_data.json`，唯一改动的数据文件）

```diff
   "id": "shen_a5",
-  "doors": [],
-  "gate": [],
+  "doors": [[26, 24]],
+  "gate": [[29, 33]],
```

- `git diff --stat` = `12 insertions(+), 2 deletions(-)`，其余 13069 行逐字节未动（改写前先验证了 `json.dumps(…, ensure_ascii=False, indent=2)` 与原文逐字节相同，所以没有格式化噪音）。
- `python lab/_enc_probe.py` → `ENC_PROBE files=168 bad=0`。
- 为什么不照抄 a4 的 13 个洞：本轮任务只要求「补一个能进的入口」，a5 的「封门祖宅」文案（`name` / `story` / `note`）与美术图都是按封门态做的，一次性全开会把设定推翻。见 §7.2 的对照数字，要不要整院可走由策划决定。

## 4. 重烘

```
cmd /c "lab\_run.cmd lab\_out_bake_a5.txt -s res://tools/bake_world_scene.gd -- --frame a5_2026"
→ BAKE_DONE frames=1 out=res://scenes/world
```
只重烘了受影响的 a5_2026，产物只有 `scenes/world/world_a5_2026.tscn` 一个文件变动。

**不要把这个 diff 当成「补了两个门洞」**：入库的 .tscn 早就过期了（a5 上次重烘是 11-29 的 `4491ed1`），此后 `scripts/world_view.gd` 有 687f44d / 39b96bc / 0afba32 / 3c76b8f / 88ca9ff 五次提交（真实地板瓦片、墙体由 quad 改逐格 sprite 等）。所以节点数是：

| | Polygon2D | Sprite2D | 总节点 |
|---|---|---|---|
| 入库版（11-29） | 305 | 410 | 722 |
| 本次重烘后 | 33 | 686 | 726 |

## 5. 回归基线：逐项变化与解释

| 套件 | 旧基线 | 新基线 | 变化解释 |
|---|---|---|---|
| `yard_entry_check`（新） | — | `fails=0 checks=61 … gates=32 doors=73` | 新增套件 |
| `scene_bake_check` | `fails=0 checks=3064` | `fails=0 checks=3616` | **+552 = a5 的 sprite 数 +276 × 每个 sprite 2 条 S8 检查**（centered / 帧内 sort_y）。276 来自 §4 的 quad→sprite 化，与门洞无关；算术精确吻合（3064 + 276×2 = 3616） |
| `greybox_check` | `standable=9665 to_a5=8237 blocked=[145,118,768,397] band 240/240` | `standable=9665 to_a5=8239 blocked=[145,118,768,395] band 240/240` | **只该动这 2 个数**：a5 多了两个可站格（院门 `(29,33)`、门洞 `(26,24)`），`to_a5`（从出生点到 a5 的可达格数）+2，`blocked_at_step` 的末步同步 −2。`standable` 不变，因为它扫的是 frames[0]（1926 帧），我没碰那帧 |
| `door_walk_check` | `fails=0 checks=68 doors=103` | `fails=0 checks=71 doors=105` | `doors` +2 就是新加的 1 个 G + 1 个 D；`checks` +3 = 每格「可站 + 可达」两条里多出来的检查 |
| `furniture_solid_check` | `fails=0 checks=29`（数据取自 `lab/_greybox_baseline.txt`） | `fails=0 checks=29` | 见 §6 的越界说明：这个套件断言「我的扫描 == 基线文件」，基线文件里的 a5 数字过期了，我按既有格式更新了它 |
| `door_check`（run_all 里的） | — | `fails=0 checks=29`，a5 `solid_rects=1204 sha=21a7dcfa9bca` | 同一原因（a5 墙矩形 1206 → 1204，两个洞格不再有墙） |
| `interior_check` | ALL PASS | `RESULT: ALL PASS` | 无变化 |
| `tile_wire_check`（窗口模式） | 文档旧值 `gaps=4 checks=39` | `fails=0 gaps=0 checks=46` | **不是我的改动**：同一时刻别的 agent 在重出 `assets/village/props2/*.png`。我只负责确认它是绿的 |
| `l10n_check` | fails=0 | `fails=0` | 它读 `lab/_l10n_l5.txt`（`lab\_l5.cmd` 的产物），因 `scene_bake_check` 数字变了需要重跑 `lab\_l5.cmd`（8 套全绿）才能保持一致 |
| a5 世界可站格 | 8691 | **8693** | +2，正是 `(29,33)` 与 `(26,24)` 两格 |

## 6. 越界说明（白名单之外动了两个文件，请复核）

1. `lab/_greybox_baseline.txt` —— **已跟踪、历史上就是专门为「基线与数据对齐」提交的文件**（见 `2197124 test(baseline)…`）。`furniture_solid_check` 断言「当前扫描 == 基线文件」，不更新它套件必红。我只改了 a5 相关的四个字段（`to_a5` 8237→8239、`blocked_at_step` 末项 397→395、`solids.a5_2026` 1206→1204、它的 sha12），并按文件既有风格加了一段带日期的说明，其它帧一个字节没动。
2. `lab/_l10n_l5.txt` —— **未入库**（`lab/*` 里只放行 `*.py/*.cmd/*.json/*.md`），只是重跑生成物。

## 7. 风险与后续

### 7.1 ⚠️ 这扇门在画面上看不见（需美术/策划拍板）

- 玩家**能走过去**（碰撞已开），但**看不到门**：截图里 a5 的南墙是一整条完整的米色抹灰带。
- 原因（读代码 + 逐像素验证）：
  - `scripts/world_view.gd:636-641` 的 `"door"` 分支是 `if _art_walls(sid2): return`——**有 base 美术图的房子，墙和门窗全是画在图里的**，引擎不再画任何门色块；
  - `_art_walls(sid)` = `_house_tex(sid)["base"] != null`（`world_view.gd:970`）；
  - `assets/village/houses/shen/a4_base.png` 院门格中心像素 = `(122,84,41)` 深木色（画了门）；`shen/a5_base.png` 同格 = `(208,184,146)` 抹灰米色（**没画门**）。
  - 这与 `docs/FEEDBACK-house-art-a4a5-exec.md:163` 的记录一致：a5 的图本来就是按封门态出的。
  - **反证**：`shen_a2` 没有 base 美术图（走色块降级路径），所以它的门是引擎画的木色块——同一份 `yard_shen_a2_gate.png` 里那排深棕色门洞看得清清楚楚。a4/a5 有图 ⇒ 引擎不画。
- 补救只有一条路（都需要 lead 授权，本轮禁区是 `assets/**`，我没动）：重出 `shen_a5` 的 base（可能连 roof）。生成器是数据驱动的，可以直接只跑一栋：
  ```
  python _ref/art/gen/_gen_shells.py shen_a5
  → assets/village/houses/shen/a5_base.png + a5_roof.png
  ```
  `main(argv)` 支持传 id 只跑指定栋（`only = set(argv)`），`DATA` 就是 `_ref/houses/houses_data.json`，所以它会按新数据把门画进去。
  ⚠️ 同一时刻 `assets/village/props2/*.png` 有近百张被别的 agent 改成未提交态 ⇒ **跑美术生成器之前必须协调**，不要覆盖别人的在制图。
- 如果美术这一路要等，建议**先别把 a5 的院门当成已交付**：宁可让玩家「看得见门但进不去」，也不要「看不见门却能穿墙」。

### 7.2 只开了一角，不是整院

同一 22×22 口径实测（a5 共 673 个室内 '.' 格）：

| 方案 | 可达 '.' 格 | 玩家实际能到的区域 |
|---|---|---|
| 现状（封门） | 0 / 673 | 只能在院墙外绕 |
| **本次修复**（院门 + (26,24)） | **195 / 673** | 院门大间 → 门房 → 垂花门/穿堂 → **中庭天井 (76/81 格)**；四个厢房/正房仍封着 |
| 再加上 a4 其余 11 个门洞 | 453 / 673 | 与 2001 帧完全一致（reach 16210） |

也就是说：「能走进院子、能在天井里逛」已经做到了；「能进厢房」没有。要不要开厢房，属于设定问题（`name`「祖宅 · 封门」、`story`、美术图都是按封门做的），请策划定，我不擅自扩大改动。

### 7.3 文案与现状的轻微矛盾

`shen_a5` 的 `name` / `story` / `note` 仍然描述「封门祖宅」。现在院门开了、玩家能进天井，文案是否需要改写，交给文案侧判断（本轮没动 `name/story/note`，避免超出任务范围）。

## 8. 复现命令

```
# 新测试（headless）
cmd /c "lab\_run.cmd lab\_out_yard_entry_check.txt -s res://_mdtest/yard_entry_check.gd"
# 重烘
cmd /c "lab\_run.cmd lab\_out_bake_a5.txt -s res://tools/bake_world_scene.gd -- --frame a5_2026"
# 六套
cmd /c "lab\_run.cmd lab\_out_scene_bake_check.txt -s res://_mdtest/scene_bake_check.gd"
cmd /c "lab\_run.cmd lab\_out_greybox_check.txt -s res://_mdtest/greybox_check.gd"
cmd /c "lab\_run.cmd lab\_out_door_walk_check.txt -s res://_mdtest/door_walk_check.gd"
cmd /c "lab\_run.cmd lab\_out_furniture_solid_check.txt -s res://_mdtest/furniture_solid_check.gd"
cmd /c "lab\_run.cmd lab\_out_interior_check.txt -s res://_mdtest/interior_check.gd"
lab\_shot.cmd lab\_out_tile_wire_check.txt -s res://_mdtest/tile_wire_check.gd   # 窗口模式
# 截图（窗口模式，脚本不入库）
lab\_shot.cmd lab\_out_yard_shot.txt -s res://lab/_yard_shot.gd
```

截图（1280×720，相机对准「院门格正南 2 格」的可站位置，即院外路面）：

| 文件 | 站位 | 说明 |
|---|---|---|
| `lab/_shots/yard_shen_a4_gate.png` | 门格 (1328,1488)，站立 (1328,1552) | 2001 帧，砖墙上的木门**清晰可见**（门是画在美术图里的那份，见 §7.1） |
| `lab/_shots/yard_shen_a5_new_gate.png` | 同上坐标 | 2026 帧，新院门位置——**墙是完整的一条米色抹灰带，看不见门（见 §7.1）** |
| `lab/_shots/yard_shen_a2_gate.png` | 门格 (912,784)，站立 (912,848) | 1951 帧，对照组（shen_a2 是 23×17 的小宅，无 base 美术图，门是引擎画的木色块） |

旁注（不影响交付，但记录在案）：a4 / a2 这两张里**玩家精灵没有出现在画面上**，a5 那张有。同一脚本、同一站位口径，差别只在帧号，怀疑与 `scripts/world_view.gd` 当时正在被改写的 `_player_inside` / 墙带绘制顺序有关（那份改动不属于本轮范围，我没碰）。三张图都可以用来判读「门在画面上长什么样」，其中 a5 的缺口问题不依赖精灵是否可见。