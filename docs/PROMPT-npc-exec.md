# N2 执行任务书 · NPC 载体（站桩 + 朝向 + y-sort 遮挡）

> 派单：lead　执行：一条执行会话　版本 v1　2026-11-27
> 上游依据：`docs/剩余工作流程表.md` P1 节、`docs/npc.md`（人物设定，**只读**）

---

## 0. 一句话目标

让五个年代帧里**各有 2 个 NPC 站在村里**，和玩家一起参与前景层 y-sort（该被墙、屋顶、树挡住的就挡住），**不参与碰撞**。

现在全仓 `npc` 只命中一条注释（`scripts/ending_report.gd:30`），`assets/` 里唯一的活人素材是主角 sheet。28 条配音没有具象载体，等于「空气在说话」。

---

## 1. 硬约束（违反即打回）

1. **不许改 `data/frames.json`**。NPC 站位放新文件 `data/npc.json`。
2. **不许把 NPC 写进 `solid_rects`**。NPC 不挡人，玩家可以直接从身上走过去（这一点和「不挡主路」不矛盾，见 §4）。
3. **不许动 `scripts/main.gd`**。本任务的接入点全部在 `scripts/world_view.gd`，理由见 §3。如果实现中你确信非改不可，**停下来写进反馈，不要自己改**。
4. **不许 push**，不许 `git add -A`，只 `git add` 你自己改的那几个文件。
5. **不许动 `assets/npc/` 以外的新美术**。现在没有立绘，用占位色块（§5）。
6. 立绘尺寸是 **1 格见方（32×32，与主角同尺寸）**。任务书里凡出现坐标，单位是**格**（1 格 = 32px），代码里是像素。

---

## 2. 现状（我已核实）

`scripts/world_view.gd` 的渲染模型：

- 一遍场景 = `_draw_back()`（背景层）+ `_draw_front()`（前景层，内部按 `sort_y` 排，`:328`）。
- 前景层条目由 `_collect_front()`（`:457`）收集，每条是 `{kind, sort_y, seq, ...}`，最后 `:537` 一次性 `sort_custom` 排序。
- `sort_y` **统一 = 精灵底边（脚那条线）**。玩家是 `player_pos.y + 14.0 * 0.7`（`:534`，14 是 `FrameData.CHAR_RADIUS`）。
- `_draw_entry()`（`:401`）按 `kind` 分派；玩家在 `"player"` 分支调 `player_ref.draw_self(offset)`。
- **注释 `:451-456` 是红线**：排序链只加不减；`_mdtest/sort_check.gd:250` 和 `_mdtest/asset_draw_check.gd:287` 断言前景层 `sort_y` 单调，改排序规则会同时打红两个检查。

`scripts/frame_data.gd` 提供 `FrameData.id`（如 `a4_2001`）、`.year`、`.shapes`、`.solid_rects`（`Array[Rect2]`）、`.hotspots`。

帧 id（五帧，执行时以 `data/frames.json` 为准）：`a1_1926`、`a2_1951`、`a3_1976`、`a4_2001`、`a5_2026`。

---

## 3. 为什么改 `world_view.gd` 而不是 `main.gd`

`_collect_front()` 已经按 `frame.shapes` 生成全部前景条目，NPC 只要**追加进去、参与同一次排序**，就自动获得正确的遮挡关系——不需要任何 z_index、不需要碰撞节点、不需要 `main.gd` 转发。

`main.gd` 是承重墙且被 N2→H1→A1 三件串行占用，能不动就不动。world_view 自己在 `_ready()` 读 `data/npc.json` 即可（和 `frame.shapes` 同一个数据源目录，导出过滤器已包含 `data/*.json`）。

---

## 4. 实现规格（照这个做，别自由发挥）

### 4.1 新文件 `data/npc.json`

```json
{
  "_note": "NPC 站位表。frame 用 frames.json 的 frame id；pos 是脚底中心像素坐标（与 player_pos 同口径）；facing 取 left/right。",
  "npcs": [
    { "frame": "a1_1926", "id": "w1", "pos": [0, 0], "facing": "left" },
    { "frame": "a1_1926", "id": "w2", "pos": [0, 0], "facing": "right" }
  ]
}
```

- `id` 只许这六个：`w1` `w2` `m1` `m2` `w3` `m3`（对应 `docs/配音台词卡-豆包.md:24-29` 的六个音色）。
- 帧 ↔ 人物映射（故事分配，不许改）：

  | 帧 id | NPC |
  |---|---|
  | `a1_1926` | `w1` `w2` |
  | `a2_1951` | `w1` `w2` |
  | `a3_1976` | `w1` `w2` |
  | `a4_2001` | `m1` `m2` |
  | `a5_2026` | `w3` `m3` |

- 同一人物跨帧用**同一张贴图**（w1 在 1926/1951/1976 是同一张）。年代变老**不在贴图上做**，将来交给后处理（色调），现在不做。

### 4.2 新文件 `scripts/npc.gd`

纯数据模块，**不 preload 任何场景/节点**，保证 `--headless -s` 能直接跑（这是你能被单测的前提，和 `frame_data.gd` 同一个理由）。

```gdscript
extends RefCounted
const PATH := "res://data/npc.json"
static func load_all() -> Array      # 返回扁平的 Array[Dictionary]，读不到就返回 []
static func ids() -> Array           # 六个合法 id（校验用）
```

要做的校验（非法就直接 `push_warning` 并跳过该条，别崩）：
- `frame` 必须是五个合法 id 之一；
- `id` 必须在六个之内；
- `pos` 必须是两个数字；
- 同一 `(frame,id)` 不许重复。

### 4.3 `scripts/world_view.gd` 的四处改动（**只许这四处**）

1. 顶部加 `const NpcData = preload("res://scripts/npc.gd")`。
2. 加成员 `var _npcs_by_frame := {}`，在 `_ready()`（`:97`）里用 `NpcData.load_all()` 灌好，按 `frame` 分桶。
3. `_collect_front()` 里，**在 `:537` 的 `sort_custom` 之前**，追加当前帧的 NPC 条目：

   ```gdscript
   for n in _npcs_by_frame.get(frame.id, []):
       var np: Dictionary = n
       var p: Vector2 = np["pos"]
       ents.append({
           "kind": "npc", "npc": np,
           "sort_y": p.y + 14.0 * 0.7,   # 与玩家同一口径（:534）
           "seq": ents.size(),
       })
   ```

   `sort_y` 不许多加任何偏移，必须是脚底。加偏移会打破 `:451` 的红线。

4. `_draw_entry()` 的 `match` 里加一个分支 `"npc": _draw_npc(...)`，并在文件末尾加：

   ```gdscript
   func _draw_npc(e: Dictionary, offset: Vector2, tint: Color,
           alpha_mul: float, grade: bool) -> void:
   ```

   画法见 §5。颜色必须走现成的 `_shade(col, tint, alpha_mul, grade)`，否则年代色调和显隐会跟其它物件对不上。

### 4.4 站位怎么定（**不许手拍**）

写 `lab/_npc_place.py`，读 `data/frames.json`，对每帧按下面顺序**确定性**生成 2 个点（同输入必得同输出，不许用随机）：

1. 候选点 = 该帧每栋 `type=="house"` 的房屋 `pos` 的**南侧**：`(hx + k*32, hy + 房屋高 + 32)`，`k ∈ {-3..3}`（离南墙 1 格外、左右各 3 格）；
2. 过滤掉「与任意 `solid:true` 的 rect/polygon/circle 相交」的点（按半径 14 的圆判）；
3. 过滤掉「落在 `road:true` 的 rect 内」的点（不挡主路）；
4. 过滤掉「与任意 hotspot 的 `pos` 距离 < 64」的点；
5. 过滤掉「与已选点距离 < 96」的点；
6. 按 `(房屋 id 字典序, k)` 取**第一条**作为甲、**下一条**作为乙。

跑完把结果写进 `data/npc.json`，并把「帧 / 人物 / 格坐标 / 落在哪栋房前」列成表贴进反馈。**这张表我要逐个核**，所以坐标必须是 32 的整数倍。

### 4.5 立绘怎么画（占位，等真图）

`assets/npc/<id>.png` 存在 ⇒ 画贴图；不存在 ⇒ 画占位色块。两者尺寸都是 1 格见方：

- 贴图：`draw_texture_rect_region` 画在 `Rect2(p.x - 16, p.y - 32, 32, 32)`（脚底对齐 `p.y`，与主角身体框 `scripts/world_view.gd:389` 同口径）；`facing == "right"` 时水平翻转。
- 占位：身体 `Rect2(p.x - 8, p.y - 22, 16, 22)` + 头 `circle(中心 p + (0,-26), 半径 7)`，颜色用下面的表；描边 1px 深色。
- 六个人一条一个颜色（区别只在占位阶段，真图到了就作废）：

  | id | 占位色 |
  |---|---|
  | w1 | `#7d6a52` |
  | w2 | `#6a5a70` |
  | m1 | `#5a6a5a` |
  | m2 | `#6a5a46` |
  | w3 | `#8a7a6a` |
  | m3 | `#4a5a72` |

**贴图路径必须是 `res://assets/npc/<id>.png`**，别搞成 `npc_<id>.png`——用户出图时就按 `<id>.png` 存，我要能直接替换。

---

## 5. 验收门禁（自己跑，把输出贴进反馈）

Godot：`D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe`
**本机唯一可用的跑法**（`Start-Process -RedirectStandardOutput` 和 `&` 在这里都会报 `Access is denied`）：

```
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/<名字>.gd > lab\_out_<名字>.txt 2>&1"
```

再 `Get-Content lab\_out_<名字>.txt`。控制台是 GBK，只认英文关键字。

| 门 | 命令 | 通过标准 |
|---|---|---|
| **G1** 新检查 | 你写的 `_mdtest/npc_check.gd` | 五帧各 2 个 NPC；无 NPC 与 `solid_rects` 相交；坐标是 32 的倍数；六个 id 全部出现至少一次 |
| **G2** 遮挡 | 同上 | 每帧至少 1 个 NPC 的 `sort_y` 小于该帧某条 `kind=="walls"` 条目的 `sort_y`（＝真的会被墙挡住） |
| **G3** 排序不许破 | `sort_check.gd` | `SORT_CHECK_DONE fails=0` |
| **G4** 前景断言不许破 | `asset_draw_check.gd` | 原有断言全过 |
| **G5** 可达性一个数字都不许动 | `greybox_check.gd` | `REACH_OK=true`、`UNEXPLAINED_BLOCKS=0`、`solids=238/299/379/649/834`、`standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]` —— **逐项对比，任何一项变了都是你把 NPC 掺进了碰撞** |
| **G6** 场景烘焙没坏 | `scene_bake_check.gd` | `SCENE_BAKE_CHECK_DONE fails=0` |

另外写 `_mdtest/npc_check.gd` 时注意：`FrameData` 要自己 `setup()`，别依赖场景树。

---

## 6. 交付白名单（只许动这些）

```
新建  data/npc.json
新建  scripts/npc.gd
新改  scripts/world_view.gd          （仅 §4.3 的四处）
新建  _mdtest/npc_check.gd
新建  lab/_npc_place.py
新建  docs/FEEDBACK-npc-exec.md
```

禁止：`data/frames.json`、`scripts/main.gd`、`scripts/frame_data.gd`、`scripts/house_shape.gd`、`assets/**`（除你不需要写）、`docs/**`（除你自己的 FEEDBACK）。**不许 push。**

---

## 7. 反馈要写什么（`docs/FEEDBACK-npc-exec.md`）

1. §4.4 的**站位表**（帧 / 人物 / 格坐标 / 哪栋房前）；
2. G1–G6 的原始输出行（照抄，别总结）；
3. `git diff --numstat`；
4. 你**不确定**的地方，一条一条列，别自己拍板：例如「w1 那张贴图到货后要不要按年代调色调」、「NPC 要不要参与 hotspot 交互」、「玩家能不能穿过 NPC 身体（现在是能，这是我定的）」。