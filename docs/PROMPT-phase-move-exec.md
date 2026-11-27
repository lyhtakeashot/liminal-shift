# 任务书 · 虚化位移改成「正常速度连续四向」（R1c）

> 作者：lead。执行：子代理 `r1-phase-move`。
> 用户原话（2026-11-27 20:07）：「主角虚化移到墙外是以正常速度移动不过角色是虚化的，不是直接弹射出去。这个时候前后左右都能移动，在离开墙体实体化后就不能再穿到墙里了，这点可能是没处理的bug」

## 0. 现状（我读代码的事实，你可以复核）

- `scripts/main.gd:320` `_process_space()`；虚化分支在 `:323`，走 `_process_phasing(delta)` 后 `return`。
- `scripts/main.gd:567` `_process_phasing()`：只认 A/D，映射成 `tl.push_in(facing)` / `tl.push_out(facing)`，而且是**离散步子**（按下立刻一步、长按 `STEP_DELAY` 后按 `STEP_INTERVAL` 连发）——**不是**按速度连续移动，也没有前后四个方向。
- 正常行走是 `:340` `tl.move_space(dir * PLAYER_SPEED * delta)`。

## 1. 要变成什么

1. **虚化期间 = 正常速度连续移动**：`dir` 四向（WASD/方向键，与平时同一套动作名），位移 `dir.normalized() * PLAYER_SPEED * delta`，**不因为虚化而变快变慢**。
2. **虚化期间忽略实体碰撞**（能穿墙），但**不能穿出世界边界**（沿用现有边界 clamp）。
3. **走出实体区域那一刻自动回复实体**：位置不再落在任何 solid 里 ⇒ `tl.phasing = false`，从这一帧起碰撞恢复。
4. **回复实体后不能再穿回去**：正常 `is_walkable()` 已经挡 solid，只要保证回复后走的就是正常路径即可（不要留「虚化刚结束还有几帧免碰撞」这种窗口）。
5. 时间轴 `W/S` 在虚化期间**照旧可用**（现有行为，别弄丢）。

## 2. 不许

- 不许改 `PLAYER_SPEED`、不许改 `STEP_DELAY`/`STEP_INTERVAL`（那是时间轴的，不是位移的）。
- 不许把玩家「弹射」到墙外（现有的 push_out 若造成跳动，就废弃它）。
- 不许动 `data/frames.json`、`assets/**`、`scripts/world_view.gd`、`scripts/hearsay.gd`。
- 不许 push、不许 `git add -A`。

## 3. 实现建议（可以不听，但要说清为什么不听）

- `scripts/timeline.gd` 加 `move_phased(delta_pos: Vector2) -> bool`：只做边界 clamp + 位置推进，**不做** `is_walkable` 判定；返回「移动后是否仍在 solid 里」。若返回 false，调用方负责把 `phasing` 置 false 并触发原有的 `phasing_changed`。
- `main.gd` 虚化分支改成：读四向 `dir` → `timeline.move_phased(dir * PLAYER_SPEED * delta)` → 若已离开实体则 `_on_phasing_changed(false)` 同一帧补一次 `_refresh_all()`。
- 虚化期间**不触发脚步音**（穿墙不该有踩地声），`player.walking` 仍按是否在动。

## 4. 门禁（自己跑，数字贴反馈）

- **P1 速度保真**：虚化中按住一个方向 60 帧（`delta=1/60`），总位移 = `PLAYER_SPEED * 1.0s`，误差 ≤2%。
- **P2 四向都能动**：上/下/左/右各测一次，位移方向与输入一致。
- **P3 无弹射**：单帧位移 ≤ `PLAYER_SPEED * delta * 1.05`，且进入/离开实体那一帧也不许跳。
- **P4 出墙即实体**：从墙内持续往外走，第一帧位置落在自由格后 `tl.phasing == false`。
- **P5 回不去**：实体化后再朝墙里走 60 帧，位置不得进入 solid（用 `is_walkable` 复判）。
- **P6 回归**：`greybox REACH_OK=true UNEXPLAINED_BLOCKS=0`、`phasing fails=0 warns=0`、`sort`/`npc`/`hearsay`/`asset_draw`/`interior` 全 `fails=0`；greybox 基线数字逐位不变。
- 新建 `_mdtest/phase_move_check.gd` 覆盖 P1–P5，输出 `PHASE_MOVE_CHECK_DONE fails=<n>`。

## 5. 交付

- 改 `scripts/main.gd`、`scripts/timeline.gd`（必要时 `scripts/player.gd`）。
- 新建 `_mdtest/phase_move_check.gd`。
- `docs/FEEDBACK-phase-move-exec.md`：改了什么、P1–P6 数字、你看出来的副作用。
- 单独 commit：`fix(move): 虚化改成正常速度连续四向，出墙即实体(R1c)`。**不许 push**。

## 6. 环境

```
GODOT = D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe
跑法：cmd /c "\"<GODOT>\" --headless --path . -s res://_mdtest/<name>.gd > lab\_out.txt 2>&1"
PowerShell 的 > 写 UTF-16，会把文件毁成二进制 —— 必须走 cmd /c。
-s 单测里 autoload 注册晚于脚本编译：脚本里不要直接写 autoload 名（如 Aud），
用 main.gd 注入或 root.get_node("Aud")。
```