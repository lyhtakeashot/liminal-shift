# FEEDBACK · 室内按地皮自动缩放（cam-zoom，2026-12-01）

任务书：`docs/PROMPT-cam-zoom-exec.md`。改动只在 `scripts/camera_rig.gd`（+ 新的
`_mdtest/camera_zoom_check.gd` / `lab/_zoom_shot.gd`），`world_view.gd` / `house_shape.gd` /
`houses_data.json` / `main.gd` / `assets/**` 一个字没碰。

## 1. 改了什么

| 位置 | 改法 |
| --- | --- |
| `camera_rig.gd:53` 起 | 新增 `INTERIOR_ZOOM_MIN = 0.55`、`INTERIOR_ZOOM_MARGIN = 64.0`（= 2 格）；`INTERIOR_ZOOM` 保留 1.0 当基准/上限 |
| `interior_zoom` / `_zoom_target` / `_zoom_from` / `_zoom_t` | 新增状态：当前生效倍率 + 0.6s 缓动 |
| `_zoom_for(r)` | `z = clamp(min(VIEWPORT.x/(lot_w+128), VIEWPORT.y/(lot_h+128)), 0.55, 1.0)` |
| `_adopt_interior_limit()` | 认下 lot 时算 z；进屋开一段缓动，**出屋立刻回 1.0** |
| `_step_zoom(delta)` | `_process` 最前面推一步（ease-out cubic，同 `AXIS_SEC`/`AXIS_EASE_POW`） |
| `_sync_scale()` | 把倍率写到节点 `scale`，户外恒 `Vector2.ONE` |
| `_clamp_interior()` | `view = VIEWPORT / interior_zoom`（原来除常量） |
| `_apply()` | 缩放分支改成 `interior_zoom != 1.0`，`position = -floor(offset * interior_zoom)` |
| `_view_half()` | 新增；`set_time_mode` 的两处 `VIEWPORT * 0.5` 换成它（zoom=1 时**逐位相同**：除以 1.0 是精确的） |

**「缩放 < 1.0 时相机目标点 = 地皮中心」没有另写 target**：z 一旦让 `VIEWPORT/z` 大于 lot，
现有 `_clamp_interior` 的两条「放得下 ⇒ 该轴居中」分支自动生效，玩家怎么走镜头都不动。

## 2. 唯一一处偏离任务书：不缩「两条边都超视口」的房子

任务书的公式是无条件按 lot 算的。按它算，超市（`market`，lot 42×28 = 1344×896）会得到
`z = min(1280/1472, 720/1024) = 0.7031`，于是 `_clamp_interior` 的 `view = (1820, 1024)`
大于整块 lot ⇒ **两轴都变成「居中」，`_clamp()` 对玩家位移不再敏感**。

`_mdtest/camera_axis_check.gd` 的 T5（时间轴取消）最后一条断言正是
`absf(want.x - cam._clamp(P_MARKET - VIEW*0.5).x) >= 1.0`（P_MARKET 与 P_MARKET_4 差 4px，
改前靠 unzoomed 的 `clampf(v.x, 2464, 2528)` 拉开 4px）。实测按公式缩 market ⇒ `camera_axis`
从 8/0 变 7/1。而 camera_axis_check 不在本次白名单里，数字又是必须逐位不变的，所以：

**规则**：`lot` 两条边同真同假时保持 1.0 ——
- 两条边都放得下（其余全部房子：磨坊/陆家/沈家 a2/玩具铺/周家……）本来就不用缩；
- 两条边都放不下（只有超市）保持改前的「在屋里走动、镜头跟着」体验，offset 逐位同改前。

仍然缩的是「一条边放得下、另一条边放不下」的房子：

| 房子 | lot（格） | lot（px） | z |
| --- | --- | --- | --- |
| `school_a5` | 38×30 | 1216×960 | **0.6618** |
| `shen_a4` / `shen_a5` | 36×36 | 1152×1152 | **0.5625** |
| `shen_a3` | 28×24 | 896×768 | **0.8036** |

要不要把超市也缩，需要 lead 拍板 **+ 同时改 camera_axis_check 的 T5**（两件事必须一起做）。

## 3. 门禁（全绿，数字逐位不变）

| 门禁 | 结果 |
| --- | --- |
| `camera_axis_check` | `CAMERA_AXIS_DONE fails=0 checks=8`，T5 落点仍是 `(2503.999, 496.0) / (2504.0, 496.0)` |
| `camera_check` | `CAMERA_CHECK_DONE fails=0` |
| `interior_check` | `RESULT: ALL PASS` |
| `greybox_check` | `standable=9665 to_a5=8241 blocked_at_step=[145,118,768,393] band 240/240` |
| `scene_bake_check` | `SCENE_BAKE_CHECK_DONE fails=0 checks=3612` |
| `interior_dark_check`（窗口） | `INTERIOR_DARK_DONE fails=0`（10 项全 PASS，O6 `cam_mid=(1824,784)` 不变） |
| `interior_frame_switch_check` | `INTERIOR_FRAME_SWITCH_DONE fails=0` |
| **新增** `camera_zoom_check` | `CAMERA_ZOOM_DONE fails=0 checks=13` |

`camera_zoom_check` 关键输出：

```
PASS Z1b_OUTDOOR_OFFSET_LEGACY       offset=(1759.998, 1440.004) position=(-1759.0,-1440.0) 期望(1760,1440)
PASS Z1c_OUTDOOR_TIME_AXIS_BITWISE   进时间轴=(1759.998,1440.004)（改前相同=true）scale=(1,1) → 退出=(1760,1440)
PASS Z2b_SMALL_HOUSE_OFFSET_LEGACY   offset=(1184.0,424.0) 改前口径=(1184.0,424.0)
PASS Z3b_SCHOOL_ZOOMED               lot=(896,1920) 1216×960 interior_zoom=0.6618 公式=0.6618
PASS Z3c_SCHOOL_LOT_INSIDE_VIEW      四边余量 左=237.9 右=237.4 上=42.6 下=42.1 px
PASS Z4a_SCALE_MONOTONIC             scale.x 61 帧：1.0000 → 0.6618 单调不回升
PASS Z4b_SCALE_NO_JUMP               最大单帧跳=0.0274（总行程 0.3382，占 8.1%）落定=36 帧
PASS Z5a_CAM_CENTER_IN_LOT_ZOOMED    屏幕中心世界坐标=(1504,2400) ∈ lot
PASS Z5b_CAM_IN_LOT_MILL_1X          O6 口径 mid=(1824,784) ∈ lot
```

Z2b 的对照物是测试里**独立重写**的一份「改前 `_clamp_interior`（zoom 恒 1）」算式，
不是去调 camera_rig 自己的函数 —— 否则改坏了两边一起坏。

## 4. 实机截图（`lab/_zoom_shot.gd`，窗口模式）

- `lab/_shots/zoom_school_in.png`：学校屋里，整块 38×30 格地皮（教学楼 + 操场）全在画面内，
  四周纯黑，左右余量 ~238px、上下 ~42px，和 Z3c 的数字一致。
- `lab/_shots/zoom_mill_in.png`：磨坊屋里对照组，zoom = 1.0，1 格仍 32px，与改前同图。

跑法：`cmd /c "lab\_shot.cmd lab_zoom.txt --path . -s res://lab/_zoom_shot.gd"`。
⚠️ 缩放是 0.6s 缓动，截图前必须把 `_process` 手动推满 60 帧，否则拍到的是 zoom=1.0 那一刻
（位置按 <1 算、画面按 1 画，整屏错位）。

## 5. 遗留 / 要注意的

1. **超市是否也要缩**（见 §2）：要缩就得连 camera_axis_check 的 T5 一起改。
2. `interior_dark_check` 的 O6 用 `cam_mid = -cam.position + VIEW*0.5`，这个算式只在
   **zoom = 1** 时成立（缩放后屏幕中心的世界坐标是 `offset + VIEW/(2*zoom)`）。它现在仍绿，
   因为 mill_a3 是 1x；哪天磨坊也被缩，O6 会误报，要按 `camera_zoom_check` 的 Z5a 改。
3. 学校操场（lot 南半）目前仍算室内（`interior_house == "school"`），所以缩放后连操场一起
   进画面、lot 外全黑 —— 这是 world_view 的判定，另一条线（interior-zone）落地后操场会变成
   户外，届时 `school` 的 lot 若随之缩小，z 会自动重算（`_zoom_for` 只吃 lot 尺寸，不用再改）。
4. 缩放档只在**进入/换一栋**时重算；同一栋屋里缩放恒定（切帧同尺寸的另一栋也不重放过渡）。