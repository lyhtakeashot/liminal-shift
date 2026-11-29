# 反馈：进屋后屋外全黑（2026-11-29 交付）

> 用户原话：「在设定里，进入房子后，外界的内容是要黑掉的，这点是为了隐藏磨坊的暗龛的
> 细节啊，而且之前指定的…进入房屋后的设计有做吗」

结论先说：**之前没有这一层**。`scripts/world_view.gd` 原来只有「进屋就不画屋顶」+
「室内地板 ×0.86（`FLOOR_DARKEN`）」两件事，屋外的一切（NPC / 树 / 路 / 别的房子）照画，
磨坊院里的石磨、老井、封层全都露在外面。这次补的是一整套「室内视图」：进屋 ⇒ 只画这一栋，
屋外纯黑；相机夹在这栋 lot 内；走出去自动恢复；进出 150ms 黑屏转场。

## 1. 需求口径的三次变化（以最后一条为准）

1. **第一次（原始派单）**：叠一层 `not 该栋 lot 矩形` 的半透黑（alpha 0.72–0.80），
   边缘留 2~3 格渐变，画面整体压暗。
2. **第二次（改成室内视图）**：不要半透，**纯黑**；只画这一栋（base + 家具 + 墙 + 玩家）；
   **坐标 1:1 不重置**（项目铁律）；相机夹在该栋 lot 内，lot 小于视口就居中显示、四周黑边；
   时间轴在室内不可用（切帧前先退出室内）；走出门口自动回外部视图；出入各 ~150ms 转场。
3. **第三次（最终，house-spec §8.0 第 3 条）**：**不写「房子不存在 ⇒ 强制退出室内」的
   特殊分支**。室内视图只是「每帧现算的判定条件」：成立 ⇒ 只画这一栋，不成立 ⇒ 外部视图。
   切到房子不存在的年份时条件自然不成立，人就待在原坐标的屋外，什么都不用做。
   室内**可以**切帧、玩家**不退出室内**、坐标**一像素不动**，家具/墙体随年份刷新。

## 2. 实现（三处，户外原有行为逐字未动）

### 2.1 `scripts/world_view.gd`：遮罩 + 洞口 + 转场（+202 行 / −2 行）

- 判定 `is_interior()`：玩家在某栋**该帧存在的房子的 wings 矩形**内 —— 与「让开屋顶」同一个
  口径（`_player_inside()`），所以**站在院子里不黑屏**（院子是 lot 内、wings 外，按用户要求
  「用 base 矩形判定而不是 lot」正好等价）。
- 洞口 `_interior_hole_rect()` = 该栋 wings 的并集，**北沿再抬 `EXTRUDE`（32px）**，
  否则墙顶/屋顶那条边会被压黑。
- 回字形纯黑：`_iv_band()` 用 4 条互不重叠的 rect 拼「外扩矩形减内扩矩形」，alpha 不叠加；
  `INTERIOR_STEPS = 2` 圈柔化（`INTERIOR_FEATHER = 16` = 半格）过渡到 `INTERIOR_MARGIN = 4096`
  的满 alpha 纯黑。4096 是「视口 + 相机滑出地图那一截」都盖得住的下限。
- 转场 `INTERIOR_FADE_TIME = 0.15`（60fps 实测 9 帧）+ **全屏黑幕**
  `_iv_curtain = pow(sin(t*PI), 0.33)`（0→1→0 三角波）：因为 a3 磨坊 lot 只有 576×544，
  比视口 1280×720 小，室内相机要「居中」⇒ 会瞬移，黑幕把那次瞬移盖住。
- 洞口 `_iv_hole` 在进屋那一刻取定，**淡出期间不跳位**，出门不会看到洞口跟着人走。
- 三张图共用一条绘制链：`_draw()` 的两条分支（时间轴 / 非时间轴）都在最后调
  `_draw_interior_view()`，所以时间轴的色差三遍也照样被盖住。

### 2.2 `scripts/camera_rig.gd`：室内夹取 + 缩放档（+59 行 / −0 行，全新增）

- `const INTERIOR_ZOOM := 1.0`（**默认必须 1.0**：用户对「1 格 = 32 屏幕像素」极敏感）
  + `var interior_limit := Rect2()`（空 Rect2 = 户外，一切走原路径）。
- `_sync_interior_limit()`：从兄弟节点 WorldView **只读**取 `is_interior()` / `interior_lot_rect()`
  （与 `_sync_backdrop()` 同一套写法，world_view 仍是判定的唯一主人），值真变了才
  `scale` + `_clamp_offset()` + `_apply()`。
- `_clamp()` 开头一个分支 → `_clamp_interior()`：可见世界矩形 = `VIEWPORT / INTERIOR_ZOOM`；
  lot 某轴塞得下就居中（`lo + sz*0.5 - view*0.5`），塞不下就 `clampf`。
- `_apply()` 的缩放分支：`position = -offset * INTERIOR_ZOOM`。
  **踩坑记录**：第一版写成 `-offset`（少了乘 zoom），缩放会把位移一起放大，屏幕落到世界另一端，
  表现是「整屏一片地面色 + 屋子在画外 + 遮罩把整屏涂黑」。`lab/_interior_probe.gd` 打
  `world.get_global_transform() * point` 一眼看出来：世界 `(1824,662)` 映到屏幕 `(2144,812)`，
  正确应是 `(640,300)`。

### 2.3 `scripts/main.gd`：室内切帧不动坐标（+13 行）

- 新增 `_step_time(dir)`：记 `was_inside` / `keep` → `tl.step_time(dir)` → 若在室内，把
  `tl.char_pos` / `player.position` / `camera_rig.set_target()` 还原回 `keep`。
  原因：`scripts/timeline.gd:446` 换帧会把 `char_pos` 吸附到「就近可站格」，不还原就不是
  「一像素不动」。三处 `tl.step_time(dir)` 调用点改成 `_step_time(dir)`。
- 没有任何「先出门 / 兜底退出」分支 —— 按最终口径，条件不成立时人就在原坐标的屋外。

## 3. 门禁（自己跑，原始输出摘录）

```
# _mdtest/interior_check.gd（未改一行）
WALLS=62 INTERIOR_CELLS=43
ROOF_ALPHA=0.0 (0=屋内看得见墙, 1=屋外看得见屋顶)
RESULT: ALL PASS

# _mdtest/interior_dark_check.gd（窗口模式，像素级）
FADE=0.15s FEATHER=16.0 STEPS=2 ALPHA=1.00
PASS O1_OUTSIDE_NO_DARK  center_diff=0.0 house=
PASS O2_INSIDE_OUTSIDE_BLACK  veiled=0.0 (base=103.3 drop=103.3) at=(288, 376) house=mill_a3
PASS O2b_INTERIOR_IS_MILL  house=mill_a3
PASS O4_INSIDE_NOT_DARK  inside_diff=0.0 (base=75.0 veiled=75.0) at=(466, 276)
PASS O6_CAM_IN_LOT  cam_mid=(1824.0, 784.0) lot=[P: (1536.0, 512.0), S: (576.0, 544.0)]
PASS O3_YARD_NO_DARK  diff=0.0 (base=141.4 veiled=141.4) at=(640, 320) house=
PASS O7_STEP_TIME_KEEPS_POS  was_inside=true after=false moved=0.0000 house= frame=a4_2001
PASS O5_FADE_FRAMES  frames=9 (60fps 期望 6~12)
PASS O5b_CURTAIN_PEAK  curtain_peak=0.99
PASS O8_NICHE_INDOOR  暗龛在屋体
INTERIOR_DARK_DONE fails=0

# _mdtest/interior_frame_switch_check.gd（室内切帧，最终口径）
PASS F1_STILL_INTERIOR  was=shen_a3 now=shen_a4 is_interior=true
PASS F2_POS_UNCHANGED  before=(640.0, 640.0) after=(640.0, 640.0) dist=0.0000
PASS F2b_PLAYER_NODE_IN_SYNC  before=(640.0, 640.0) after=(640.0, 640.0)
PASS F3_FURNITURE_FROM_NEW_FRAME  frame=a4_2001 furn 51→76 hole_changed=true
PASS F4_FALLBACK_LEAVES_INTERIOR  before=mill_a3 now= frame=a4_2001 pos (1790.0, 800.0)→(1790.0, 800.0)
PASS F4b_CAM_UNCLAMPED  scale=(1.0, 1.0) limit=[P: (0.0, 0.0), S: (0.0, 0.0)]
INTERIOR_FRAME_SWITCH_DONE fails=0
```

六套回归 + 动过 camera_rig / main.gd 之后必须补的几套：

```
greybox_check       standable=9665  to_a5=8177  blocked_at_step=[145,155,793,395]   ← 逐位不变
scene_bake_check    SCENE_BAKE_CHECK_DONE fails=0 checks=3064
asset_draw_check    fails=0
npc_check           fails=0
sort_check          fails=0
phasing_check       fails=0 warns=0
camera_check        CAMERA_CHECK_DONE fails=0
camera_band_check   GRID_STANDABLE=46599 worst_screen_bottom=512 → RESULT checks=32 FAILS=0
hearsay_check       ALL PASS（含内嵌 npc/sort/asset_draw 套件）
audio_wire_check    fails=0 warns=0
phase_move_check    fails=0
```

跑法（本机唯一正确姿势，`>` 重定向拿不到 Godot 输出）：

```
cmd /c "lab\_run.cmd  lab\_x.txt --path . -s res://_mdtest/xxx.gd"     # headless
cmd /c "lab\_shot.cmd lab\_x.txt --path . -s res://_mdtest/xxx.gd"     # 窗口模式（要像素就用这个）
```

## 4. 磨坊暗龛：确认在屋内，坐标没问题

- `mill_a3` 家具 `暗龛 @ [1,1,1,4] * CLUE` → 世界矩形 `(1568,544)-(1600,672)`；
  该栋 wings `[[0,0,15,11]]` → 世界 `(1536,512)-(2016,864)`。**完整包在屋内**。
- 左小间（col 1..2 / row 1..4）自成一体，`interior_check` 里那条
  `PROP 神龛 at (6.0, 2.0) dist=4.5 reachable=false` 说的是神龛从外面够不着，与本条无关。
- 截图 `interior_dark_mill_niche.png` 里它就是左小间那根淡色高柜，人站在里面能看见，
  而屋外是纯黑 —— 需求要的效果成立。
- 顺带：石磨 / 老井 / 封层本来就在院子里（wings 外），进屋后被纯黑盖住，这正是「藏细节」。

## 5. 截图（`lab/_shots/`）

| 文件 | 内容 |
| --- | --- |
| `interior_dark_outside.png` | 站在磨坊院子里（室外），世界正常、屋顶在、石磨/老井/封层都在 |
| `interior_dark_inside.png` | 站在磨坊大间，只看得见这一栋，四周纯黑，HUD 照常 |
| `interior_dark_mill_niche.png` | 站在左小间，暗龛可见、屋外纯黑 |
| `interior_zoom1.png` | 缩放 A 档（`INTERIOR_ZOOM = 1.0`，1 格 = 32 屏幕像素，与户外同一网格） |
| `interior_zoom2.png` | 缩放 B 档（临时把 `INTERIOR_ZOOM` 改 2.0 跑出，跑完已改回 1.0） |

A/B 差别：A 档磨坊只占屏幕中间一块（576×544 居中，左右各 352、上下各 88），细节偏小；
B 档屋内铺满全屏、家具与人物都大一倍，但 1 格变成 64 屏幕像素，和户外不是一套网格。

生成脚本：`lab/_interior_shots.gd`（跑法见 §3 的 `_shot.cmd`）。
坑：**一个进程里第一张 `get_image()` 会漏画玩家**，所以每张图前必须 `world.queue_redraw()`
+ await 3 帧 + 空拍一次再取图（`_shot()` 里已经这么写）。

## 6. 自认最丑三处

1. **出屋那一瞬的洞口是「定住的」**：`_iv_hole` 进屋时取定、淡出期间不跳位，于是出门的 150ms 里
   镜头还在移、洞口已经不动，能看到「黑框到边了、屋子的边缘还在走」。要治得让洞口在淡出期间
   跟着镜头衰减而不是原地不动，但那又会回来「洞口跟着人跳」的老问题。
2. **转场中途反向会重算黑幕**：0.15s 内进出再进，`_iv_curtain` 从 0 重新起算，理论上会
   「黑到一半突然亮一下」。没有专门用例覆盖，属于没撞上但不敢保证的坑。
3. **lot 小的房子在 A 档只占屏幕中间 45%**：a3 磨坊 576×544 居中后四周一圈黑边，
   街面上一半是黑框。要么接受（1 格 = 32 像素的铁律优先），要么开 `INTERIOR_ZOOM = 2.0`
   （B 档），但那是换一套网格 —— 这个取舍得用户拍板，我没替他定。

另记两条工程债：`INTERIOR_MARGIN = 4096` 是拍出来的魔数（视口 1280×720 + 相机滑出地图的距离，
真要严谨应该按 `max(世界尺寸, 视口)` 算）；遮罩是「一层层 `draw_rect` 叠回字形」，
`INTERIOR_STEPS` 一调大就变成几十个 rect，将来要做平滑渐变得换 shader。