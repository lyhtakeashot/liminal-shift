# 任务书：陆家豁免 + 磨坊 a3 双态（house-variants）

> 签发：lead      时间：2026-11-30 12:00      预计：2~2.5 小时
> 基线 HEAD：`0d86574`

## 0. 两件事，同一批文件

### A. a3 陆家不算房子（roofless）

`lu_a3` 的 `demolished` 有 19 格（外圈整片塌），它是残墙不是房子。要求：

- 玩家走进 `lu_a3` 的占地**不再触发室内视图**（不黑屏、不进屋视图、不出现"整栋居中"的取景）；
- 墙照旧挡人（碰撞不变）；
- 换到 a1/a2 帧时它是完好的房子，**照旧是室内**。

实现：`_ref/houses/houses_data.json` 的 `lu_a3` 记录加 `"roofless": true`；`scripts/world_view.gd` 判「玩家在某栋屋体里」的那处（`_player_inside` 的调用点 / `is_interior` 的数据源）跳过 `roofless` 房；`scripts/house_shape.gd` 若也判室内，同步。

### B. 磨坊 a3 两个状态

同一栋房子、同一份家具与检视，**只有墙体与暗龛不同**：

| 状态 | 触发条件 | 西侧 `x=1, y=1..4` 四格 | 暗龛家具 |
|---|---|---|---|
| 合拢态（默认） | `EvidenceStore.is_collected("mill::账桌") == false` | **画成墙且挡住人**（与渲染同源） | 不存在、不可检视 |
| 敞开态 | 该证据已收集 | 现状：地面 + 龛（墙在外）、可见三层 | 出现、可检视 |

- **两态的 `wings` / `lot` / `rooms` / `partitions` / `doors` / `gate` / `furniture` 列表完全相同**，差异只有「`x=1, y=1..4` 这 4 格是墙还是龛」。
- 账桌、凳在**两态都能检视**，文案一字不改。
- 暗龛的 `hidden_until` 机制保持（`mill::账桌`）；合拢态它是墙内的一部分，看不出有洞。
- **切换时机**：玩家在屋内检视完账桌那一刻，房子立刻变成敞开态（不需要跳帧、不需要重进）。

推荐实现（可自选，但要写清理由）：`HouseShape.house(id)` 内部按证据状态返回变体的 dict；变体可以在 `houses_data.json` 里写成第二条记录（如 `mill_a3_open` + `"variant_of": "mill_a3"` + `"open_when": "mill::账桌"`），也可以写成基准记录里的 `"open_extra": {...}`。**不要让调用方到处判状态**。

## 1. 白名单

只许改/新建：
- `_ref/houses/houses_data.json`
- `scripts/house_shape.gd`
- `scripts/world_view.gd`
- 新建 `_mdtest/house_variant_check.gd`
- 新建 `_mdtest/roofless_check.gd`
- 新建 `docs/FEEDBACK-house-variants.md`

**严禁碰**：`scripts/camera_rig.gd`（另一个 agent 正在重写）、`scripts/main.gd`、`scripts/timeline.gd`、`data/frames.json`、`scripts/frame_data.gd`、`scripts/player.gd`、`assets/**`、`scripts/hud.gd`、其他 `_mdtest/*`（若发现哪个过期只能改报告、不许改）。

**同一时间另一个 agent 在重写 `scripts/camera_rig.gd`**：你跑检查时它会变，与你的改动无关；`interior_dark_check` / `camera_*` 的红不要归因给自己，也不要修。

## 2. 门禁 `_mdtest/house_variant_check.gd`

| 编号 | 断言 |
|---|---|
| V1 | 合拢态：`x=1,y=1..4` 四格在 `wall_render_cells` 里，且 `solid_rects` 含这四格（**逐格相等**，D1 那条铁律不许破） |
| V2 | 敞开态：这四格不在 `wall_render_cells`，也不在 `solid_rects` |
| V3 | 两态的 `furniture_rects` 除暗龛外**逐条相同**（按 name+rect 排序后比对） |
| V4 | 合拢态：账桌、凳可检视（在 `hotspots`/`furniture_rects` 里）；暗龛**不在** |
| V5 | 敞开态：账桌、凳、暗龛三者都在 |
| V6 | 检视账桌唤起状态切换：收集前 `house("mill_a3")` 合拢、收集后立即敞开（同一进程内，不跳帧） |
| V7 | 合拢态 `x=1,y=1..4` 中心点 `is_free == false`（走不进去）；敞开态仍不可达（被墙包着）|
| V8 | 其余 21 栋房屋的 `wall_render_cells` / `solid_rects` / `furniture_rects` 与改前**逐格相同** |

输出末行 `HOUSE_VARIANT_DONE fails=<n> checks=<m>`。

## 3. 门禁 `_mdtest/roofless_check.gd`

| 编号 | 断言 |
|---|---|
| R1 | a3 帧把玩家放进 `lu_a3` 占地内 ⇒ `WorldView.is_interior() == false` |
| R2 | 同上位置，黑幕不生效（`_iv_target == 0.0`） |
| R3 | 切到 a2 帧后同一坐标（陆家完好）⇒ `is_interior() == true` |
| R4 | `lu_a3` 的墙碰撞逐格不变（`solid_rects` 与改前相同） |
| R5 | 只有 `lu_a3` 带 `roofless`，其余 21 栋没有 |

输出末行 `ROOFLESS_DONE fails=<n> checks=<m>`。

## 4. 基线会影响，必须如实记录

- 合拢态多 4 格墙 ⇒ `greybox_check` 的 `standable` 会从 **9665 掉到 9661**（±4，以实测为准）。
- 这不是回归，是规格变化。**你要做的**：
  1. 跑 `greybox_check` 拿到真实数字；
  2. 把「改前 9665 → 改后 X，差正好 4，原因 = 磨坊合拢态西侧 4 格变墙」写进 `docs/FEEDBACK-house-variants.md`；
  3. **不要去改** `_mdtest/greybox_check.gd` 或 `lab/_greybox_baseline.txt`（那是 lead 的活）。

## 5. 必须自己跑完并贴原始输出

```
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/house_variant_check.gd > lab\_out_variant.txt 2>&1"
```
另外：`roofless_check`、`greybox_check`、`scene_bake_check`、`interior_check`、`door_walk_check`、`furniture_solid_check`、`furn_check`、`niche_hidden_check`。

环境（照抄，别摸索）：
- Godot：`D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe`
- 跑法只有 `cmd /c "\"<godot>\" --headless --path . -s res://_mdtest/<n>.gd > lab\_out_<n>.txt 2>&1"` 然后读文件。
- 改文件只用 edit/write，**绝不要** `(Get-Content -Raw) -replace | Set-Content`（会按 ANSI 毁文件）。改完跑 `python lab/_enc_probe.py`，必须 `bad=0`。
- 读中文 JSON 用 python，不要 PowerShell `ConvertFrom-Json`（GBK 会炸）。
- 改过 PNG 不需要；本任务不动 PNG。

提交纪律：一次一条 `git add <路径> && git commit -- <路径>`。禁止 `add -A`/`commit -a`/`amend`/`reset`/`rebase`/`stash`/`checkout --`。不许 push。

## 6. 反馈文件必须写

1. 你选了哪种变体实现、为什么
2. V1–V8、R1–R5 原始输出
3. 两张截图（窗口模式）：`lab/_shots/mill_a3_closed.png`（合拢态，西墙是一整堵）、`lab/_shots/mill_a3_open.png`（敞开态，龛与三层可见），以及 `lab/_shots/lu_a3_nointerior.png`（站在陆家残墙里、没有黑屏）
4. greybox 基线变化的实测对照
5. 你认为最可能被用户否掉的一点