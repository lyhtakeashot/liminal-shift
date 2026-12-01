# 室内缩放取景（ROUND-4 B 线）

> 白名单：`scripts/camera_rig.gd`、`_mdtest/camera_zoom_check.gd`（新建）、`lab/_zoom_shot.gd`（新建/可改）、
> `docs/FEEDBACK-cam-zoom.md`（新建）。
> **禁区（正在被另一条线改，绝对不要碰）**：`scripts/world_view.gd`、`scripts/house_shape.gd`、
> `_ref/houses/houses_data.json`、`scripts/main.gd`、`assets/**`。
> 也不许改 `scripts/timeline.gd`、`scripts/player.gd`。**不许 push。**

## 现象（用户原话）

「学校太大了，需要以玩家为视线中心有点偏转吧，或者说要把摄像头的缩放调大点，现在东西是看不全的」

`school_a5`（小学）的地皮是 `lot [0,0,38,30]`，5 帧里 `a5_2026` 的 `school` 栋更大；
视口 1280×720、1 格 = 32px ⇒ 一屏只能装 40×22.5 格，38×30 格的地皮放不下。

## 要做的事

在室内视图下，让**整栋房子尽量装进视口**：
- 缩放常量 `INTERIOR_ZOOM` 从「固定 1.0」改成**按当前这栋房子的地皮尺寸算**：
  `z = min(1.0, min(VIEWPORT.x / (lot_w*TILE + 2*MARGIN), VIEWPORT.y / (lot_h*TILE + 2*MARGIN)))`
  `MARGIN` 取 2 格；结果夹到 `[0.55, 1.0]`。
- 缩放仍然「只影响室内视图」，户外保持 1.0，**户外行为必须与改前逐位相同**。
- 缩放到 <1.0 时，室内相机目标点改为**地皮中心**（这样房子居中、四周留边）；=1.0 时保持现有
  `_clamp(player_centered)` 行为。过渡仍用现有的 0.6s 缓动，不要在缩放切换时闪。
- 进屋/出屋、时间轴进出、切帧这些既有路径不许回归。

## 已有事实（别重复挖）

- `scripts/camera_rig.gd` 里有 `AXIS_SEC := 0.6`、`AXIS_EASE_POW := 3.0`、`_axis_t`、
  `_clamp()`、`_edge_ease`、`BAND_TOP`、`SAFE_BOTTOM`；`_apply()` 里设 `scale`。
- 室内判定由 `world.interior_house`（String，空 = 户外）给出；地皮矩形可用
  `HouseShape.house(id)["lot"]`（`preload("res://scripts/house_shape.gd")`）自己算，
  **不要**去读 `world_view.gd` 的私有成员。
- 已有门禁：`_mdtest/camera_check.gd`、`_mdtest/camera_axis_check.gd`（8 项）、
  `_mdtest/interior_dark_check.gd`（10 项，必须窗口模式跑）、`_mdtest/interior_check.gd`。

## 门禁（必须新增 + 全绿）

`_mdtest/camera_zoom_check.gd` 至少：
- Z1 户外缩放进出后恢复 1.0，且 offset 与改前逐位相同。
- Z2 小房子（如 `lu_a2`，lot 小于视口）室内缩放仍为 1.0。
- Z3 大房子（`school_a5`）室内缩放 <1.0 且地皮四边都在视口内（打印 4 边余量像素）。
- Z4 缩放切换过程中不出现 `scale` 跳变（逐帧打印 `scale.x` 单调）。
- Z5 `interior_dark_check` O6（相机在 lot 内）仍 PASS。

## 回归（必须全绿，数字不许变）

```
camera_axis 8/0   camera_check 0   interior_check ALL PASS
greybox: standable=9665 to_a5=8241 blocked_at_step=[145,118,768,393] band 240/240
scene_bake 3612/0
```

跑法固定：`cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/<名>.gd > lab\_o.txt 2>&1"`；
`interior_dark_check` 必须**去掉 `--headless`**（要真实渲染才能比像素）。
写文件只用 `edit`/`write` 工具（PowerShell 的 `Set-Content`/`-replace` 会按 ANSI 毁 UTF-8）。

## 交付

一次提交一条命令：`git add <路径> && git commit -m "..." -- <路径>`；禁止 `commit -a`/`amend`/`reset`/`stash`。
`docs/FEEDBACK-cam-zoom.md` 写：现象 → 证据（改前/改后余量数字）→ 改法 → 遗留。
时间很紧（距截止约 13 小时），不要重构。
