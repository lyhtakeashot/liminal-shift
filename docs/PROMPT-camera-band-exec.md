# R1a 任务书：相机不再把玩家塞进字幕框（2026-11-27 17:55 签发）

> 执行会话：`r1-camera`。lead 验收。
> 这是 T1 试玩前必须修的第一条已知 bug（流程表 §9 第 1 条）。

## 1. 现象

玩家走到**某一帧地图的最南沿**时，画面不能再往下滚，玩家就落到屏幕底部，
被**底部字幕框**挡住 —— 字幕一出，人看不见了。

实测数据（2026-11-27，`lab/_shots/`）：字幕框在 720p 窗口里约占 `y = 547 .. 680`；
玩家身体高 64px、脚底锚点 `player_pos.y + 14`。

## 2. 根因

`scripts/camera_rig.gd` 把 `offset` 直接 `clamp` 到 `[0, world_size - VIEWPORT]`：
地图南沿滚到底时相机停住，玩家继续往南走 ⇒ 屏幕坐标一路下移到字幕带里。

## 3. 目标

**任何一帧、任何可达位置，玩家身体的任何一个像素都不进入屏幕 `y ≥ 字幕框上沿` 的区域。**

做法自由（推荐：给 `offset.y` 加一条下界，保证「玩家屏幕 y ≤ 安全线」优先于「不超出地图」），
但必须满足：

- 不许改 `world_size`、视口尺寸、玩家速度、碰撞半径、任何 `solid` 数据；
- 不许改字幕框自身位置/尺寸（那是 HUD 的排版，动了会连锁）；
- 地图南沿之外**不许**画出一片空白/黑边 —— 如果你的方案会让世界露边，就要保证露边区域与地图底色同色，或者改用「玩家屏幕 y 上限」方案（推荐后者，最简单也最稳）。

## 4. 白名单

| 动作 | 路径 |
|---|---|
| 改 | `scripts/camera_rig.gd` |
| 新建 | `_mdtest/camera_band_check.gd` |
| 新建 | `docs/FEEDBACK-camera-band-exec.md` |
| 产出 | `lab/_shots/band_south_<frame>.png` × 5（每帧最南可达点） |

**禁改**：`scripts/world_view.gd`（另一个会话正在写它）、`data/**`、`scripts/main.gd`、`scripts/hud.gd`、`scripts/player.gd`、其它 `docs/**`、`assets/**`。
**不许 `git push`，不许 `git add -A`。**

## 5. 门禁（每条都要原始输出）

| 编号 | 断言 |
|---|---|
| C1 | `camera_band_check.gd`：对 5 帧各取「本帧最南的可站立点」（用与 `_mdtest/greybox_check.gd` 相同的方法得到，或直接扫 `standable` 网格取最大 y），把玩家放到那里，断言 `玩家屏幕矩形.bottom <= 字幕上沿 - 4px` |
| C2 | 同一检查里断言：地图最北/最东/最西三个边界**行为不变**（offset 仍被夹在合法范围内，不出现负偏移） |
| C3 | 窗口模式截图 5 张，人工目视：人完整、脚在地面、没有黑边 |
| C4 | 回归：`sort_check` / `npc_check` / `asset_draw_check` / `phasing_check` / `scene_bake_check`(checks=3046) / `interior_check`(ALL PASS) 全绿 |
| C5 | greybox 基线逐位不变：`solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、`standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`UNEXPLAINED_BLOCKS=0` |

> C5 的意义：相机只该影响「看」，不该影响「能走到哪」。数字一动就是改坏了。

## 6. 跑法

```powershell
$g='D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe'
cmd /c "`"$g`" --headless --path . -s res://_mdtest/camera_band_check.gd > lab\_out_cam.txt 2>&1"
Get-Content lab\_out_cam.txt -Encoding UTF8
# 截图去 --headless（要开窗口）
```

- 控制台 GBK，只 grep 英文关键字。`user://logs` 打不开 = 沙箱噪声。
- `tl.index` 初始落在 start_frame=A5(4)，回退用 `step_time(-1)`。
- 改 PNG 后必须 `--import`（本任务应该用不到）。

## 7. 反馈要求

`docs/FEEDBACK-camera-band-exec.md` 里贴：C1–C5 的**实测原文**、你选的方案与理由（一句话）、
以及「这个方案在什么情况下仍会挡到人」（如果有，如实写）。