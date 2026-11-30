# FEEDBACK — camera axis（屋内切时间轴以「玩家」为中心）

日期：2026-11-30　执行者：camera-axis　任务书：`docs/PROMPT-camera-axis-exec.md`

---

## 1. 改了什么、为什么

上一轮 `cam-settle` 加进来的是**两套触发、一个落位目标**：切帧触发一次、进屋触发一次，都把镜头缓动到
「房屋居中」的位置。问题是「进屋」和「切帧」都发生在玩家已经站好的时刻，镜头却要**再动一下**——
用户要的恰好相反：切帧时镜头一步都不动，只有进入/退出时间轴这两次状态切换才允许移动。

所以整套删掉，**只留 `set_time_mode()` 这一个入口**：

- 删除：`SETTLE_SEC`、`SETTLE_MIN_PX`、`settle_t/_from/_to`、`_settle_anchor`、`_settle_fresh`、
  `_last_frame_id`、`_frame_id_known`、`_detect_settle()`、`_read_frame_id()`，以及 `_process` 里
  「检测到切帧就重开过渡」「进屋就重开过渡」两处触发。`scripts/camera_rig.gd` 里 `grep -i 'settle'` 已无命中。
- 新增两个时长常量：`AXIS_IN_SEC = 0.25`、`AXIS_OUT_SEC = 0.45`（scripts/camera_rig.gd:78-79）。
- 新增过渡状态：`_axis_t`（< 0 = 没有过渡）、`_axis_from`、`_axis_to`、`_axis_dur`、`_axis_out`、`_axis_anchor`（scripts/camera_rig.gd:82-87）。

三条路径：

| 时机 | 动作 | 落点 |
| --- | --- | --- |
| 屋内 → 时间轴 | `_start_axis_tween(..., 0.25, false)`，smoothstep 缓动 | `target_pos - VIEWPORT*0.5`（**不夹取**，允许越出 lot） |
| 时间轴内切帧 | 什么都不做 | `frozen_offset` 逐位不变（每帧直接赋值，不 lerp、不夹取） |
| 时间轴 → 空间轴（屋内） | `_start_axis_tween(..., 0.45, true)`，smoothstep 缓动 | `_clamp(target_pos - VIEWPORT*0.5)`（回到跟随时的合法落点） |

- 过渡中玩家一动就取消：只有「回空间轴」这一段的锚点参与判定
  （`_axis_out and target_pos.distance_to(_axis_anchor) > 1.0` ⇒ `_axis_t = -1.0`），取消后当帧照常进入跟随分支。
  进时间轴那段不判——时间轴里玩家本来就走不动（scripts/main.gd:362 只吃 W/S 推帧）。
- 过渡走完 `_axis_t = -1.0`，**直接交还原有的 `_process` 逻辑**，没有第二套跟随代码。

取值理由：0.25s ≈ 15 帧，是「能看清滑过去、又不觉得卡」的下限；0.45s ≈ 27 帧，
回空间轴要重新看整栋房子，比进屋慢一点才不晕。

户外路径一个字没动：`set_time_mode(true)` 在屋外仍是 `frozen_offset = offset`（原地冻结），
`_process` 的户外冻结分支、`_edge_ease`、`_clamp`、`_apply` 全部保持原样。

---

## 2. 门禁原始输出

### 2.1 `_mdtest/camera_axis_check.gd`（headless）

```
AXIS_IN_SEC=0.25 AXIS_OUT_SEC=0.45 FOLLOW=9.0 VIEW=(1280.0, 720.0) WORLD=(4800.0, 3600.0)
CLEAN settle_const=false settle_state=false detect_settle=false read_frame_id=false
PASS T1  ENTER 0.25s→player_centered space_off=(1184.0, 360.0) want=(1150.0, 440.0) d@0.25s=(0.0, 0.0) d@16f=(0.0, 0.0) later_bitwise_stable=true dur=0.25
PASS T8  UNCLAMPED offset=(1150.0, 440.0) player_centered=(1150.0, 440.0) in_lot=false lot=[P: (1536.0, 512.0), S: (576.0, 416.0)] clamp(player_centered)=(1184.0, 360.0) 夹取会挪 114.0px
PASS T2  CUT_FRAME_OFFSET_STILL pre=(1150.0, 440.0) cut=(1150.0, 440.0) bitwise=true frame=a3_1976 lot_a2=[P: (1536.0, 512.0), S: (576.0, 416.0)] lot_a3=[P: (1536.0, 512.0), S: (576.0, 544.0)]
PASS T3  PUSH_3_FRAMES pre_cut=(1150.0, 440.0) pushed=[(1150.0, 440.0), (1150.0, 440.0), (1150.0, 440.0)] bitwise_all_same=true
PASS T6  CHAR_POS_FROZEN 0.000000 ≤1e-6 ⇒ pos_ok=true drift=0.000000 全程仍在屋内=true pos=(1790.0, 800.0)
PASS T4  EXIT 0.45s→clamp(player_centered) from=(1150.0, 440.0) want=(1184.0, 360.0) d0=114.0 用 28 帧(0.45s=27) seq[0..3]=113.542449951172..107.235168457031 mono=true end=(1184.0, 360.0) closed=true +30f=0.0 dur=0.45
PASS T5  CANCEL time_off=(2500.0, 520.0) entry_done=true mid(5f)=(2500.0, 517.8357) t=0.08 → +4px ⇒ t=-1.00 offset=(2500.6, 496.0) → 60f 落点=(2503.999, 496.0) 活目标=(2504.0, 496.0)
PASS T7  OUTDOOR enter_offset=(1760.0, 1440.0) frozen_after_30f=(1760.0, 1440.0) bitwise_same=true enter_t=-1.0 out_t=-1.0 legacy_eq=10/10 []
CAMERA_AXIS_DONE fails=0 checks=8
```

两条实现细节值得记一笔：

- T4 不能用 `_axis_t` 硬步 27 帧判结束——浮点累加会停在 0.44999999999999973，`k >= 1.0` 不成立；
  改成「逐帧步进 + 断言 ≤ 28 帧（0.45s = 27）」。
- 「第一帧没有瞬移」的判据是 `ds[0] >= d0*0.9`，不是「第一帧完全不动」——smoothstep 第一步本来就有位移。

### 2.2 另外八套（末行）

```
camera_check          CAMERA_CHECK_DONE fails=0
camera_band_check     RESULT checks=32 FAILS=0
interior_check        RESULT: ALL PASS
interior_dark_check   INTERIOR_DARK_DONE fails=0        （窗口模式）
greybox_check         REACH_OK=true
scene_bake_check      SCENE_BAKE_CHECK_DONE fails=0 checks=3064
phasing_check         PHASING_CHECK_DONE fails=0 warns=0
door_walk_check       DOOR_WALK_DONE fails=0 checks=68 doors=103
```

`greybox_check` 的 `REACH_MAP`：

```
REACH_MAP={ "standable": 9665, "to_a5": 8237, "blocked_at_step": [145, 118, 768, 397], "band_total": 240, "band_full": 240, "band_ratio": "100%", "ratio": "85%" }
```

---

## 3. 截图

`_mdtest` 里跑不出画面，另写了一个一次性取证脚本（`lab/_axis_shot.gd`，lab 全被 gitignore）：
`cam.set_process(false)` + 手动步进 `_process(1/60)`，`await process_frame ×4` 再
`await RenderingServer.frame_post_draw` 后 `root.get_texture().get_image()`。

三张图都在 mill（a2）里，坐标 `(1790, 800)`：

1. `lab/_shots/axis_space.png` — 空间轴（改前后行为一致）：`offset=(1184, 360)`，玩家屏幕 `(606, 440)`。
2. `lab/_shots/axis_time.png` — 切进时间轴：`offset=(1150, 440)`，玩家屏幕 `(640, 360)`（正中）。
3. `lab/_shots/axis_back.png` — 切帧到 a3 再切回空间轴：`offset=(1184, 424)`，玩家屏幕 `(606, 376)`。

![空间轴](lab/_shots/axis_space.png)
![时间轴](lab/_shots/axis_time.png)
![切回空间轴](lab/_shots/axis_back.png)

三次 offset 打印：`space_off=(1184, 360) time_off=(1150, 440) cut_off=(1150, 440) back_off=(1184, 424)`，
中途 `cut_moved=true`（a2 → a3 那一帧 offset 逐位相等，画面当然也没有跳）。

补充一张大房子的（market，lot `1344×896 @ (2464, 320)`，玩家 `(3140, 1080)`）：

![大厅时间轴](lab/_shots/axis_time_market.png)

`space_off=(2499.999, 496)` → `time_off=(2500, 720)`，lot 在屏幕上 `y = -400 .. 496`。

---

## 4. 我觉得别扭的地方

1. **大房子的上沿整块切掉**。market 的 lot 高 896 > 视口 720，玩家居中时 lot 屏幕 `y = -400 .. 496`，
   楼体北侧 400px（差不多是两排房间）直接看不见，画面从 HUD 顶条下沿就是屋子内部。
   这是「不夹取」这条要求在大房子上的直接后果——按要求做对了，但观感上「进时间轴＝房子没了一半」。
2. **小屋的上沿也顶到了 HUD**。mill a2 玩家居中 `offset=(1150, 440)`，lot 屏幕 `y = 72 .. 488`，
   屋顶盖画到 y≈34，正好贴着顶条（32px）——再高一点就会被 HUD 吃掉屋顶。
3. **回空间轴的落点会随「房屋高度」变**。a2 → a3 切一帧后退出，`offset.y` 从 360 变 424（lot 高了 128px，
   居中位置低 64px）。玩家位置在时间轴里根本没动，切回空间轴却整整下移 64px。这是「房屋居中」固有的，
   但它和「切帧镜头一步不动」放在一起看，用户可能会觉得前后不一致。
4. 时间轴里玩家被钉在正中，**连一步都走不了**（scripts/main.gd:362 只吃 W/S），画面又不动，
   不进 HUD 看「时间轴 · TIME」很容易以为卡死了。

---

## 5. 发现但没修的 bug

1. **某些前景物件会把玩家整块盖住**（不是本次改动引入的）。market 屋里把玩家摆在 `(3140, 1000)`
   （院子偏北），截图上那个点就是空地板；打印出来 `visible=true / modulate=(1,1,1,1) /
   global_position=(640,360) / phasing=false / _body_alpha()=1.0` 全都正常，说明不是隐藏、
   是 `WorldView._draw()` 的排序链里后面的条目（地板/家具那一类）把它整块刷掉了。
   玩家画在 `WorldView._draw()` 内部（scripts/world_view.gd:33-34 注释写了原因），
   排序键 `sort_y = player_pos.y + 9.8`（scripts/world_view.gd:754），所以「脚线比它大的家具」永远盖在上面。
   换成 `(3140, 1080)` 就正常了——同一栋房子、只差 80px。
2. **直接改 `tl.index` 不会重算 phasing**。`step_time()`（scripts/timeline.gd:136）才会按
   `solid_free(char_pos)` 调 `enter_phasing()/exit_phasing()`，`toggle_axis()`（scripts/timeline.gd:128）不动 phasing。
   我的两个 `_place()` 都补了这一步，否则 HUD 残留「虚化中」、`player.gd:117` 在时间轴虚化时
   只画 `PHASING_ALPHA_TIME = 0.16`，截图里人几乎看不见。
3. **进屋/出屋那一跳靠黑幕藏**（scripts/world_view.gd:1555-1573 的注释）；
   屋内 → 屋内切帧时 `nt = interior_alpha` 不变、转场不重启（scripts/world_view.gd:1614），
   黑幕恒 0 —— 所以本次「切帧不动」是真的把画面钉死了，没有任何遮挡可用。