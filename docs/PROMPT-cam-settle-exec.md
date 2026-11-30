# 任务书：屋内切帧的镜头落位过渡（cam-settle）

> 签发：lead      时间：2026-11-29 19:55      预计：1~1.5 小时
> 前置：HEAD 在 `44c9acc`（door-semantics 之后）

## 0. 一句话

**屋内切帧时，镜头先稳在"玩家居中"，再用 0.45 秒漂到"这一栋整体显现"的常规位置。**

## 1. 问题（已定位，不要重新调查）

`scripts/camera_rig.gd:150-160` `_clamp_interior()`：lot 塞不下视口时把镜头夹在 lot 内。
切帧后房子本身变了（1976 磨坊 与 2001 磨坊的 lot 不同）⇒ lot 矩形变 ⇒ `_clamp_offset()` 把 offset 直接搬到另一个值 ⇒ 屏幕整体平移，而玩家世界坐标一格没动。
用户观感："主角瞬移了"，而本作核心玩法是"位置不动，时间在动"，这个观感直接伤害核心表达。

同理，**进屋/出屋**时 `_sync_interior_limit()`（`:180-192`）里那次 `_clamp_offset()` 也会跳 —— 同一套修法覆盖。

## 2. 行为规格

新增状态机（**全部在 `scripts/camera_rig.gd` 内部实现**）：

```
settle_t < 0            → 非过渡态，走现有逻辑，逐字不变
settle_t ∈ [0, SEC]     → 过渡态：offset = lerp(player_centered, settled_target, ease(settle_t/SEC))
settle_t > SEC          → 收尾：settle_t = -1，offset = settled_target，交回常规逻辑
```

- `player_centered = target_pos - VIEWPORT * 0.5`（**不夹取**，允许为负）
- `settled_target = _clamp(player_centered)`（即现有夹取结果：室内走 `_clamp_interior`，户外保持原路径）
- 缓动：`ease = k*k*(3-2*k)`（smoothstep），`k = clampf(settle_t / SEC, 0, 1)`
- `const SETTLE_SEC := 0.45`，**单独一个常量，注释写明"这是体验参数，改它不用动别处"**
- 过渡态里**不再调用** `_clamp_offset()`（否则又会被搬回去），只 `_sync_backdrop()` + `_apply()`

### 触发条件（自己检测，不许改 `scripts/main.gd`）

`_process()` 里，在 `_sync_backdrop()` 之前记两个 key：

1. `interior_limit` 变化（进屋/出屋）→ 触发
2. `WorldView.frame.id` 变化 **且** 当前在室内 → 触发

两者都要在**同一帧**把 `settle_t` 置 0，并且**只在进入过渡的那一帧**把 `offset` 直接设成 `player_centered`（不要 lerp 起步，要瞬间稳住）。
`time_mode == true` 时也要能触发：过渡态优先级高于 `frozen_offset` 冻结，过渡结束后把 `frozen_offset = settled_target`（否则下一次 `_process` 又跳回旧冻结值）。

### 取消条件

过渡中若 `target_pos` 相对进入过渡时的位置移动超过 **1.0px**，立刻 `settle_t = -1`，交回常规跟随（玩家在走，镜头该跟着走）。

### 户外不许变

`interior_limit` 为空且帧没变时，`_process` 的行为必须与改前**逐字等价**（`camera_check.gd` 与 `camera_band_check.gd` 必须保持全绿）。

## 3. 白名单

**只许改**：
- `scripts/camera_rig.gd`
- 新建 `_mdtest/camera_settle_check.gd`
- 新建 `docs/FEEDBACK-cam-settle.md`

**严禁碰**：`scripts/world_view.gd`、`scripts/main.gd`、`scripts/timeline.gd`、`scripts/hud.gd`、`data/**`、`_ref/**`、`assets/**`、`_mdtest/camera_check.gd`、`_mdtest/camera_band_check.gd`、`_mdtest/interior_dark_check.gd`（若 O6 因过渡期变红，**在反馈里报告并给出建议改法，不要自己改**）。
不许 push、不许 `git add -A`、不许 `commit -a`/`amend`/`reset`/`rebase`/`stash`/`checkout --`。
一次提交一条命令：`git add <路径> && git commit -- <路径>`。

## 4. 门禁 `_mdtest/camera_settle_check.gd`（headless 可跑）

用 `get_node_or_null("/root/Main")` 不行就 `load("res://scenes/main.tscn").instantiate()` 的标准套路（参考 `_mdtest/interior_dark_check.gd` 的取法）：

| 编号 | 断言 |
|---|---|
| S1 | 屋内切帧后**第一帧**：玩家屏幕坐标 = 屏幕中心（\|dx\|≤1.5px、\|dy\|≤1.5px） |
| S2 | 过渡结束后：`offset == _clamp(player_centered)`（±0.5px）；且 `interior_limit` 非空时 offset 落在此 lot 的合法区间内 |
| S3 | 过渡期间 `abs(offset.x - settled.x) + abs(offset.y - settled.y)` **单调不增**（允许 0.5px 抖动） |
| S4 | 过渡中把玩家推移 4px ⇒ 下一帧 `settle_t` 立即归 -1，且 `offset` 开始跟玩家 |
| S5 | 户外切帧：`offset` 前后**完全相等**（逐位），不触发过渡 |
| S6 | 全程 `target_pos` 世界坐标零位移（切帧前后 `dist == 0.0`，容差 1e-6）——这是本作核心承诺的回归保护 |
| S7 | 进屋（户外→室内）也触发：进入瞬间玩家居中，之后落到 lot 内 |
| S8 | `time_mode == true` 且屋内切帧：过渡结束后 `frozen_offset == settled_target`（不留旧冻结值） |

输出格式与其他检查一致：每条 `PASS`/`FAIL` 一行，末行 `CAMERA_SETTLE_DONE fails=<n> checks=<m>`。

## 5. 必须自己跑完并贴原始输出

```
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/camera_settle_check.gd > lab\_out_settle.txt 2>&1"
```
外加 `camera_check`、`camera_band_check`、`interior_check`、`interior_dark_check`、`greybox_check`、`scene_bake_check`、`phasing_check`、`door_walk_check`。
`greybox_check` 的 `REACH_MAP={standable:9665, to_a5:8237, blocked_at_step:[145,118,768,397], band 240/240}` 必须逐位不变。

## 6. 反馈文件 `docs/FEEDBACK-cam-settle.md` 必须写

1. 改了什么、为什么这样改（含 `SETTLE_SEC` 取值理由）
2. 八条门禁的原始输出
3. 三张截图（窗口模式）：`lab/_shots/settle_0ms.png`（切帧瞬间，玩家居中）、`lab/_shots/settle_half.png`（约 0.2s）、`lab/_shots/settle_end.png`（落位）——用 `lab/_settle_shot.gd` 自己写
4. 你觉得别扭的地方（例如：过渡期房子边缘滑过屏幕是否难看、0.45 秒是否太长/太短）
5. 任何被你发现但没修的 bug（不要顺手修）