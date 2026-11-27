# R1b 任务书：a4/a5 的老槐还是绿圆圈（2026-11-27 18:30 签发）

> 执行会话：`r1-tree`。lead 验收。这是 T1 试玩前必须修的第二条已知 bug（流程表 §9 第 2 条）。

## 1. 现象

`a4_2001` 和 `a5_2026` 的「老槐」在地图上是一个**直径 6 格 / 10 格的纯色绿圆**（还有一圈亮部圆），
因为 `scripts/asset_draw.gd` 的 `SCENE_FILES` 里这两个帧**没有 `tree` 条目** ⇒
`_prop_tex()` 拿不到贴图，退回 `_draw_prop()` 的色块分支。

A5 尤其难看：`shapes[9]` r=160（10 格），一个巨大的绿色甜甜圈压在路口正中间，
把 `w3`(2048,1600) / `m3`(2048,1728) 两个 NPC 整个盖住 —— 玩家走到 a5 只看见一片绿，看不见人。

## 2. 已有的美术

`assets/village/scene/` 里现成有三棵树的 32px 贴图（RGBA，四周透明）：

| 文件 | 尺寸 | 备注 |
|---|---|---|
| `tree_a1.png` | 64×64 | 2 格 |
| `tree_a2.png` | 128×128 | 4 格 |
| `tree_a3.png` | 192×192 | 6 格 ← **推荐 a4 用** |
| `tree_old_4x5.png` | 64×80 | 16px 时代的旧件，别用 |

`_prop_box()` 的落点规则是「底边对齐圆的底边、宽度 = 直径」，所以 **贴图原生尺寸 = 2×radius** 时最清晰：
`radius 96` 配 192×192 正好 1:1，不缩放。

## 3. 要做的事

### 3.1 给 a4 / a5 接上真树（`scripts/asset_draw.gd`）

在 `SCENE_FILES` 的 `"a4_2001"` 和 `"a5_2026"` 两个字典里各加一行 `"tree": "assets/village/scene/tree_a3.png"`。
**不要动 SHARED_SCENE**（那会影响别的帧）。

### 3.2 把 a5 的老槐缩回 6 格（`data/frames.json`）

`a5_2026` 的 `shapes[9]`：`radius` `160 → 96`。理由：320px 的框要把 192px 的贴图放大 1.67 倍，
像素会大小不一；96 才是 1:1。**同一帧其他字段一个字节都不许动。**
改完重烘这一帧的 `scenes/world/a5_2026.tscn`（`tools/bake_world_scene.gd -- --frame a5_2026`）。

### 3.3 让 a5 的两个 NPC 站到树前面（`data/npc.json` + `data/frames.json`）

老槐的树干在 `center.y + radius` = `1664 + 96 = 1760` 这一线上；`_collect_front()` 按 sort_y 深度排序，
所以 **y < 1760 的 NPC 会被树冠挡住（这是正确的前后关系，不是 bug）**。
现在 `w3`(2048,1600) / `m3`(2048,1728) 都在树冠底下 —— 要么挪到树干南侧，要么挪到树冠东西两侧。

要求：
- 两个 NPC 的 `pos` 改到**树下但不在树冠盒子里**：树冠盒 = `x ∈ [1952,2144]`、`y ∈ [1568,1760]`，
  所以安全区是 `y ≥ 1776` 或 `x ≤ 1936` / `x ≥ 2160`；
- 必须仍在**可站立格**上（`lab/_npc_place.py` 的过滤口径：不相交 solid、不落 road、离 hotspot ≥ 64、彼此 ≥ 96）——
  优先直接改 `lab/_npc_place.py` 的选点约束（把「与 label 含『槐』的 circle 的盒相交」列为排除项）再重新生成，别手改坐标；
- `data/frames.json` 里 a5 那条旁听 zone 的 `at` 必须跟着挪到两个 NPC 的中点（误差 ≤ 8px，H9 防漂移门禁）。
- `facing` 保持原样。

## 4. 白名单

| 动作 | 路径 |
|---|---|
| 改 | `scripts/asset_draw.gd`（只加两行 tree 映射） |
| 改 | `data/frames.json`（a5 shapes[9].radius、a5 zone.at） |
| 改 | `data/npc.json`（a5 两条的 pos） |
| 改 | `scenes/world/a5_2026.tscn`（重烘产物，diff 不可读，正常） |
| 改 | `lab/_npc_place.py`（选点约束） |
| 新建 | `_mdtest/tree_prop_check.gd` |
| 新建 | `docs/FEEDBACK-r1b-tree-exec.md` |
| 产出 | `lab/_shots/tree_a4.png`、`tree_a5.png`（实机，含 NPC 与玩家同屏） |

**禁改**：`scripts/world_view.gd`、`scripts/main.gd`、`scripts/camera_rig.gd`（另一个会话正在写它）、`scripts/hearsay.gd`、`assets/**`、其它 `docs/**`。
**不许 `git push`，不许 `git add -A`。**

## 5. 门禁

| 编号 | 断言 |
|---|---|
| T1 | a4/a5 两帧 `_prop_tex(fid,"老槐",r)` 返回非 null，且 `_prop_box` 的宽 = 192（a4: r96；a5: r96） |
| T2 | 实机截图：a5 里玩家站进旁听 zone 时，`w3` 与 `m3` **两个人都完整可见**（不被树冠盖住） |
| T3 | a4 的老槐也变成贴图（截图为准） |
| T4 | `hearsay_check` / `npc_check` / `sort_check` / `npc_era_check` / `phasing_check` / `scene_bake_check`(checks=3046) / `interior_check`(ALL PASS) 全绿 |
| T5 | greybox 逐位不变：`solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、`standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`UNEXPLAINED_BLOCKS=0` |

> T5 为什么该不变：树是 `solid:false`，改 radius 只影响「画」不影「走」。数字一动就是改坏了，停下来查。

## 6. 跑法

```powershell
$g='D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe'
cmd /c "`"$g`" --headless --path . -s res://_mdtest/<name>.gd > lab\_out_<name>.txt 2>&1"
Get-Content lab\_out_<name>.txt -Encoding UTF8
# 重烘：cmd /c "\"$g\" --headless --path . -s res://tools/bake_world_scene.gd -- --frame a5_2026 > lab\_bake.txt 2>&1"
# 截图去掉 --headless；tl.index 初始在 A5(4)，回退用 step_time(-1)
```

- `data/frames.json` 是 UTF-8 中文 JSON：**别用 PowerShell 的 `ConvertFrom-Json` 读**（GBK 会炸），用 python。
- 落盘前先验证 json 往返字节一致（`lab/_seam_fix.py` 里有现成写法），只改目标字段。

## 7. 反馈

`docs/FEEDBACK-r1b-tree-exec.md`：T1–T5 实测原文、你选的落点方案与理由、
以及「a5 现在还有哪些地方一眼假」的老实话。