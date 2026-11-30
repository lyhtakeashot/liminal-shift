# 任务书：镜头改成「时间轴钉玩家 / 空间轴回房屋」（camera-axis）

> 签发：lead      时间：2026-11-30 12:00      预计：1.5 小时
> 基线 HEAD：`0d86574`（含今天的落位过渡，**这套要整套删掉**）

## 0. 用户口径（原话）

> 「玩家在时间轴切换的时候，以玩家为视角中心，且摄像头放缩不变，在玩家切换回空间轴时，再把房屋作为摄像头的中心，再进行平移」

已核实：时间轴里玩家**不能移动**（`scripts/main.gd:308-311` → `_process_time()` 只吃 W/S 推帧；A/D 只在 `if tl.phasing:` 那条虚化分支里有效）。所以不需要"跟随"，钉住即可。

## 1. 要实现的三个行为

### B1 进入时间轴（SPACE → TIME，且玩家在屋内）

- 目标偏移 `target = target_pos - VIEWPORT * 0.5`（**玩家居中，不夹取**，允许越出 lot）
- 用 **0.25s smoothstep** 从当前 offset 缓动到该目标
- 到位后**完全定死**：时间轴期间 offset 逐位不变，不跟随、不夹取、不重算

### B2 时间轴内切帧

- `offset` **逐位不变**（这是核心承诺：位置不动、时间不动、镜头也不动）

### B3 退出时间轴（TIME → SPACE）

- 目标 = `_clamp(player_centered)`（屋内走 `_clamp_interior`，户外走现有 `_edge_ease`）
- 用 **0.45s smoothstep** 缓动过去，之后交回常规跟随
- 过渡中玩家一动（位移 > 1px）立刻取消过渡、直接交回跟随

### 户外保持原样

户外进/出时间轴**行为必须与改前逐位相同**（进冻结、出不跳）。本任务只改「屋内」这条路径。

## 2. 要删掉的东西

把今天 `cam-settle` 加的那套（`SETTLE_SEC` / `_settle_*` / 切帧触发 / 进屋触发 / `SETTLE_MIN_PX` 的全部逻辑）**整套删干净**，不要留两套逻辑。删完 `scripts/camera_rig.gd` 应该比现在简单。

`_mdtest/camera_settle_check.gd` 整个重写成 `_mdtest/camera_axis_check.gd`（旧文件删掉，uid 一并删），旧门禁 S1c（落差过小不触发）已无意义。

## 3. 白名单

只许改/新建：
- `scripts/camera_rig.gd`
- 删除 `_mdtest/camera_settle_check.gd` + `.uid`，新建 `_mdtest/camera_axis_check.gd` + `.uid`
- 新建 `docs/FEEDBACK-camera-axis.md`

**严禁碰**：`scripts/main.gd`、`scripts/world_view.gd`、`scripts/timeline.gd`、`scripts/hud.gd`、`data/**`、`_ref/**`、`assets/**`、其他 `_mdtest/*`（`interior_dark_check` 若在时间轴里因「相机不在 lot 内」变红，**报告并按建议改法写进反馈，不要自己改**）。

**同一时间另一个 agent 在改 `_ref/houses/houses_data.json` + `scripts/house_shape.gd` + `scripts/world_view.gd`**：你跑检查时那几处会变，`house_variant_check` 的红不归你。

## 4. 门禁 `_mdtest/camera_axis_check.gd`

| 编号 | 断言 |
|---|---|
| T1 | 屋内进时间轴：0.25s 后 `offset == player_centered`（±0.5px），再之后任意帧**逐位不变** |
| T2 | 时间轴内切帧（a2→a3）：切帧当帧 `offset` 与切帧前**逐位相等** |
| T3 | 时间轴内连续推 3 帧：`offset` 全程逐位不变 |
| T4 | 退出时间轴：0.45s 内 `abs(offset - clamp_target)` 单调不增，0.45s 后与 `_clamp(player_centered)` 相等（±0.5px） |
| T5 | 退出过渡中把玩家推 4px ⇒ 过渡立即取消、offset 开始跟玩家 |
| T6 | 全程 `tl.char_pos` 零位移（切帧/切轴前后 `dist == 0.0`，容差 1e-6） |
| T7 | 户外进/出时间轴：`offset` 与改前逐位相同（与 `camera_check.gd` 的旧断言同口径） |
| T8 | 屋内进时间轴后，镜头**允许**越出 lot（断言 `offset` 落在 player_centered，而不是被夹回 lot 里） |

输出末行 `CAMERA_AXIS_DONE fails=<n> checks=<m>`。

## 5. 必须自己跑完并贴原始输出

`camera_axis_check`、`camera_check`、`camera_band_check`、`interior_check`、`greybox_check`、`scene_bake_check`、`phasing_check`、`door_walk_check`。
`interior_dark_check` **必须窗口模式**（headless 会卡死在 `frame_post_draw`），用 `cmd /c "lab\_shot.cmd"` 那套跑。
`greybox_check` 的 `REACH_MAP` 必须与改前逐位一致（另一个 agent 可能会动它，若数字变了先看 `standable` 是不是 9661，那是他的规格变化，**不是你的**）。

环境：
- Godot：`D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe`
- 跑法只有 `cmd /c "\"<godot>\" --headless --path . -s res://_mdtest/<n>.gd > lab\_out_<n>.txt 2>&1"`。
- 改文件只用 edit/write，**绝不要** `(Get-Content -Raw) -replace | Set-Content`。改完跑 `python lab/_enc_probe.py`，必须 `bad=0`。

提交纪律：一次一条 `git add <路径> && git commit -- <路径>`。禁止 `add -A`/`commit -a`/`amend`/`reset`/`rebase`/`stash`/`checkout --`。不许 push。

## 6. 反馈文件必须写

1. 新的状态机图（文字版即可）与删掉了哪些常量/字段
2. T1–T8 原始输出
3. 三张截图（窗口模式）：`lab/_shots/axis_time_player_center.png`（屋内时间轴，玩家正中）、`lab/_shots/axis_cut_same.png`（切帧当帧，构图与上一张逐像素相同除家具）、`lab/_shots/axis_back_house.png`（回空间轴，整栋居中）
4. `0.25s` / `0.45s` 两个时长的取值理由；你觉得哪个可能太慢
5. 你认为最可能被用户否掉的一点