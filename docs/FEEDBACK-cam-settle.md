# 反馈：屋内切帧的镜头落位过渡（cam-settle，2026-11-29）

任务书 `docs/PROMPT-cam-settle-exec.md`。只改 `scripts/camera_rig.gd`，
新增 `_mdtest/camera_settle_check.gd`（门禁 S1–S8 + S1b/S1c，共 10 条）与 `lab/_settle_shot.gd`（四连拍）。
`scripts/main.gd`、`scripts/world_view.gd`、`data/**`、`assets/**` 一个字没动。

> **本版改了起点（相对第一稿）**：第一稿按任务书字面让镜头在切帧那一帧先跳到「玩家居中」，
> 实测这一跳有 190px，**比旧行为那一跳还大**。原因是**屋内切帧没有黑幕**（见 1.1），
> 所以「先居中」不是过渡，是换了个更大的瞬移。现在起点改成「切帧前那一帧已经在用的 offset」，
> 切帧那一帧画面**逐位不动**，之后再缓动到常规夹取位。

---

## 1. 改了什么、为什么这样改

### 1.1 病灶

`_clamp()` 的输入（`player_centered`）在切帧那一刻没变，**但夹取矩形（这一栋的 lot）变了**，
于是 `offset` 被从「a2 的 lot 中心」直接搬到「a3 的 lot 中心」——整屏平移，
而玩家世界坐标一格没动。观感就是「主角瞬移」，跟本作「位置不动、时间在动」正面冲突。

实测（磨坊，A2 1951 → A3 1976）：lot 从 576×416 变 576×544，`offset.y` 一帧内 360 → 424。
磨坊两轴都塞得下视口，所以镜头恒定钉在 lot 中心，这一跳是**纯跳、连缓动都没有**。

**为什么不能靠黑幕兜住**：`scripts/world_view.gd:1614` 是
`var nt := interior_alpha if hole.size != Vector2.ZERO else 0.0` —— 屋里→屋里切换时 `nt` 不变，
转场不重启，`_iv_curtain` 恒为 0。`INTERIOR_FADE_TIME`（0.15s）只覆盖「进屋 / 出屋」，
**屋内切帧从来就是硬切**。所以切帧那一帧必须自己「纹丝不动」，任何位移都是玩家眼里的一次跳。

### 1.2 修法（`scripts/camera_rig.gd`）

`_process` 只在最前面插入三步，**常规逻辑那 5 行逐字未变**：

```
_process(delta):
  ① _detect_settle()                       # 自己读 WorldView，Main 不通知
  ② 过渡中 target_pos 相对 _settle_anchor 挪了 >1px ⇒ settle_t = -1（取消）
  ③ 过渡中：offset = settle_from.lerp(settle_to, smoothstep(t/SETTLE_SEC))
            → _sync_backdrop() + _apply() → return   # 不调 _clamp_offset()
  ──── 以下与改动前完全一致 ────
  target = time_mode ? frozen_offset : _edge_ease(target_pos - VIEWPORT/2)
  offset = offset.lerp(target, clamp(delta*FOLLOW,0,1))
  _clamp_offset(); _sync_backdrop(); _sync_interior_limit(); _apply()
```

新增成员：`const SETTLE_SEC := 0.45`、`const SETTLE_MIN_PX := 3.0`、`settle_t`（<0 非过渡）、
`settle_from`、`settle_to`、`_settle_anchor`、`_settle_fresh`（进入那一帧 offset 原样保持、不步进）、
`_last_frame_id`、`_frame_id_known`。

触发检测 `_detect_settle()`：

| 条件 | 含义 |
|---|---|
| `_read_interior_limit() != interior_limit` | 进屋 / 出屋 |
| `WorldView.frame.id` 变了 **且** 当前 `interior_limit.size.x > 0` | 屋内切帧（lot 可能变、也可能没变） |

命中时：

- `settle_from = offset` —— **切帧前那一帧已经应用的 offset 原样保留**。这是本版的关键：
  切帧那一帧不许有任何位移（S1 断言逐位相等）。
- `settle_to = _clamp(target_pos - VIEWPORT/2)` —— 按**新的** lot 算（进屋时新 lot 要在这里认下来）。
- **落差 < 3px 直接不触发**（`SETTLE_MIN_PX`）：market 的 a4→a5 两帧 lot 完全相同，落差恒 0，
  没有动的必要，也就不该进状态机（S1c）。
- 进屋 / 出屋走同一条路：`settle_from` 是切之前那一帧的户外 offset，
  先从那一刻的取景开始动，而不是先硬切到室内夹取位（S7）。

三个实现细节值得记：

1. **为什么进屋那一路在 `_detect_settle()` 里就把新 lot 认下来**：`settle_to` 必须按**新的**
   lot 算；而 `_sync_interior_limit()` 里顺带的那次 `_clamp_offset()` 正是本任务要修掉的那次瞬移，
   过渡期不许发生。所以把 `_sync_interior_limit()` 拆成 `_read_interior_limit()` /
   `_adopt_interior_limit()`（只读 + 只写状态，**不夹取**），过渡期由检测函数自己认，
   常规路径的 `_sync_interior_limit()` 行为与以前完全一样。
2. **过渡期不调 `_clamp_offset()`**：否则又被搬回瞬时值，过渡等于不存在。
3. **`time_mode` 收尾要跟着落定**：收尾时若还在时间轴里，`frozen_offset = settle_to`，
   否则下一次 `_process` 的常规路径 `target = frozen_offset` 会把镜头拽回旧冻结值（S8 验这条）。

### 1.3 `SETTLE_SEC = 0.45` 的取值理由

- 0.45s ≈ 27 帧 @60fps，正好是「一眼看清这一栋整体显现」的最短时长；再短（≤0.25s ≈ 15 帧）
  就变成「啪一下」，跟没有过渡差不多。
- 上限来自打断感：切帧本身是本作的爽点（干脆），超过 0.5s 就开始「等我」。
- 取 0.45 而不是 0.4：这版落差只有 64px（纯纵向），smoothstep 中段本来就走得慢，
  0.4s 的收尾会显得更「蹭」。
- **这是一个体验参数，只调这一个数**，其余不用动。代码里已就地标明。

### 1.4 已知的时序差（故意不特殊处理）

子节点 `_process` 晚于父节点 `Main`，`WorldView.refresh_interior()` 又晚于 `CameraRig._process`，
所以**切帧那一帧读到的 `interior_house` 还是上一帧的房子**（旧 lot）。下一帧 lot 真变了会再触发一次。

这版里第二次触发是**安全的**：`settle_from = offset`，而第一帧 offset 还没动过 ⇒ 第二次的起点
和第一次完全一样，观感上仍然是一次过渡。只有进屋那一路需要「新 lot 当帧就认」，已在
`_detect_settle()` 里处理（`_read_interior_limit()` 是直接读 `WorldView.interior_lot_rect()`，
不等 `refresh_interior()`）。

`_mdtest/camera_settle_check.gd` 里 `world.call("refresh_interior")` 是**手工替 WorldView 补的那一帧**
（真实游戏里由 `WorldView._process` 做），所以门禁里只触发一次。

---

## 2. 门禁原始输出

### 2.1 `_mdtest/camera_settle_check.gd`（headless，10 条）

```
SETTLE_SEC=0.45 SETTLE_MIN_PX=3.0 FOLLOW=9.0 VIEW=(1280.0, 720.0) WORLD=(4800.0, 3600.0)
S1_LOTS a2=[P: (1536.0, 512.0), S: (576.0, 416.0)] a3=[P: (1536.0, 512.0), S: (576.0, 544.0)] pre_offset=(1184.0, 360.0) frame=a3_1976
PASS S1  CUT_FIRST_FRAME before=(1184.0, 360.0) after=(1184.0, 360.0) bitwise=true player_screen (606.0, 440.0)→(606.0, 440.0) disp=0.000000 settle_t=0.000
PASS S1b  ENTERED_TRANSITION settle_t=0.000 settle_from=(1184.0, 360.0) settle_to=(1184.0, 424.0) drop=64.00px
PASS S3  MONOTONIC start=64.0px seq=[64.0, 63.74, 63.0, 61.81, 60.2, 58.23, 55.92, 53.33, 50.47, 47.41, 44.17, 40.79, 37.31, 33.78, 30.22, 26.69, 23.21, 19.83, 16.59, 13.53, 10.67, 8.08, 5.77, 3.8, 2.19, 1.0, 0.26, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
PASS S2  SETTLED offset=(1184.0, 424.0) clamp(player_centered)=(1184.0, 424.0) lot=[P: (1536.0, 512.0), S: (576.0, 544.0)] settle_t=-1.00
S2_STATE settle_from=(1184.0, 360.0) settle_to=(1184.0, 424.0) player_centered=(1150.0, 440.0) clamp_ref=(1184.0, 424.0)
PASS S6  TARGET_NO_WORLD_MOVE pre=(1790.0, 800.0) post=(1790.0, 800.0) dist=0.000000000
PASS S1c  SMALL_DROP lot_same=true settle_t=-1.0 before=(2500.0, 496.0) after=(2500.0, 496.0) disp=0.000000 drop=0.000px
PASS S7  ENTER before_inside=false offset_out=(1150.0, 640.0) first_frame=(1150.0, 640.0)(bitwise=true) player_screen (640.0, 160.0)→(640.0, 160.0) disp=0.000000 settle_t=0.00 → offset=(1184.0, 424.0) clamp=(1184.0, 424.0) lot=[P: (1536.0, 512.0), S: (576.0, 544.0)] interior=mill_a3
PASS S5  OUTDOOR_FRAME before=(1760.0, 1440.0) after=(1760.0, 1440.0) bitwise_equal=true settle_before=-1.0 settle_after=-1.0 frame=a2_1951 interior=
PASS S4  CANCEL out=(2499.999, 1040.0) trigger=(2499.999, 1040.0)(settle_t=0.000 settle_to=(2500.0, 496.0)) → 3帧 (2499.999, 1021.345) → +4px ⇒ settle_t=-1.0 → 远挪 (3340.0, 880.0) → 落点 (2528.0, 496.0) / 活目标 (2528.0, 496.0)
PASS S8  TIME_MODE settle_t_at_cut=0.00 cut_offset=(1184.0, 360.0)(bitwise=true) frozen0=(1184.0, 360.0) frozen_after=(1184.0, 424.0) offset=(1184.0, 424.0) settled=(1184.0, 424.0)
CAMERA_SETTLE_DONE fails=0 checks=10
```

场景选取（都是实测坐标，不是估的）：

- S1/S1b/S2/S3/S6：a2 1951 → a3 1976（磨坊，lot 576×416 → 576×544），`main._step_time(1)` 真实入口，
  站位 (1790,800)（a2/a3 两帧 `tl.solid_free()`）。**S1 是逐位相等（`==`）**，
  不是近似：`before == after == (1184,360)`，玩家屏幕位移 `0.000000`。
- S1b：落差 64px ⇒ 必须真进过渡（`settle_t = 0`，`settle_from != settle_to`）。
- S1c：market a4→a5，两帧 lot 完全相同 ⇒ 落差 0 < 3px ⇒ 不触发（`settle_t = -1`）。
- S7：院子 (1790,1000) → 屋内 (1790,800)，第一帧 offset 必须还是户外那一刻的 (1150,640)；
  之后才走到 (1184,424)。
- S5：户外 (2400,1800) 切 a1 → a2，逐位相等。
- S4：站在 market 南侧屋外 (3140,1400) 进屋触发过渡，3 帧后把玩家推 +4px ⇒ 取消；
  再远挪到 (3340,880)，60 帧后必须落在 `_clamp(新位置) = (2528,496)`，
  而且落点与「活目标」相同 ⇒ 取消后没有残留死目标。
- S8：先进时间轴再切帧，验 `frozen_offset` 跟着落定。

S3 的距离序列是 64 → 0（曼哈顿距离），27 帧走完，之后一直是 0；**全程单调不增**，没有一步回弹。

### 2.2 另外八套（末行）

```
camera        CAMERA_CHECK_DONE fails=0
camera_band   RESULT checks=32 FAILS=0
interior      RESULT: ALL PASS
interior_dark INTERIOR_DARK_DONE fails=0          （必须窗口模式，headless 下卡在 frame_post_draw）
greybox       REACH_OK=true (期望 true：卡点全部可解释)
              REACH_MAP={ "standable": 9665, "to_a5": 8237, "blocked_at_step": [145, 118, 768, 397], "band_total": 240, "band_full": 240, "band_ratio": "100%", "ratio": "85%" }
scene_bake    SCENE_BAKE_CHECK_DONE fails=0 checks=3064
phasing       PHASING_CHECK_DONE fails=0 warns=0
door_walk     DOOR_WALK_DONE fails=0 checks=68 doors=103
```

`greybox` 的 `REACH_MAP` 与原基线**逐位一致**（standable 9665 / to_a5 8237 /
blocked_at_step [145,118,768,397] / band 240/240），户外行为没有被动到；
`camera_band` 32 条全绿也确认了户外夹取与 band 逻辑逐字等价。

`interior_dark` 全项 PASS：

```
PASS O1_OUTSIDE_NO_DARK  center_diff=0.0 house=
PASS O2_INSIDE_OUTSIDE_BLACK  veiled=0.0 (base=103.3 drop=103.3) at=(288, 376) house=mill_a3
PASS O2b_INTERIOR_IS_MILL  house=mill_a3
PASS O4_INSIDE_NOT_DARK  inside_diff=0.0 (base=75.0 veiled=75.0) at=(466, 276)
PASS O6_CAM_IN_LOT  cam_mid=(1824.0, 784.0) lot=[P: (1536.0, 512.0), S: (576.0, 544.0)]
PASS O3_YARD_NO_DARK  diff=0.0 (base=141.4 veiled=141.4) at=(640, 320) house=
PASS O7_STEP_TIME_KEEPS_POS  was_inside=true after=false moved=0.0000 house= frame=a4_2001
PASS O5_FADE_FRAMES  frames=9 (60fps 期望 6~12)
PASS O5b_CURTAIN_PEAK  curtain_peak=0.99
PASS O8_NICHE_INDOOR  墙基暗龛在屋体（数据坐标，不看见性）
INTERIOR_DARK_DONE fails=0
```

---

## 3. 四张截图（窗口模式，`lab/_settle_shot.gd`）

> `lab/` 是 scratch 目录，`.gitignore` 里 `lab/*` 只放行 `*.py` / `*.cmd` / `*.json` / `*.md`
> （`lab/_shots/` 也整个被排除）。所以**脚本和四张图不入库**，留在工作区，随时可重出：
> `cmd /c "lab\_shot.cmd lab\_out_settle_shot.txt --path . -s res://lab/_settle_shot.gd"`

站位 (1650,800) —— 磨坊屋内**唯一**在 a2 与 a3 两帧都 `tl.solid_free()` 的候选点（lab 探针实测）。
a2 的 lot 576×416 ⇒ 镜头钉 (1184,360)；a3 的 lot 576×544 ⇒ 钉 (1184,424)。
所以这段过渡是**纯纵向 64px**，玩家屏幕 x 恒 466：

| 切帧前（a2） | 切帧那一帧（a3） | 约 0.18s | 落位 |
|---|---|---|---|
| 玩家屏幕 (466, **440**) | (466, **440**)，逐位同 | (466, 417) | (466, **376**) |

量出来的硬证据（不是看）：四张图各扫第 360 行「第一个非黑像素的列」，
`pre_first_lit_x=344 cut_first_lit_x=344` ⇒ 房子左边缘在两帧同一列。

```
SHOT cam_pre=(1184.0, 360.0) cut=(1184.0, 360.0) t0.2=(1184.0, 383.2127) end=(1184.0, 424.0) settle_t=-1.00 house=mill_a3 phasing=false
FRAMING pre_first_lit_x=344 cut_first_lit_x=344 same=true offset_bitwise_same=true
```

### 切帧前：a2 的最后一眼（对照组）

![settle_pre](../lab/_shots/settle_pre.png)

### 切帧那一帧：a3 出现，取景一格没动

![settle_cut](../lab/_shots/settle_cut.png)

和上面那张逐像素比，房子边缘、玩家、HUD 底板都在原位；变的只有屋内陈设和左上角年份。

### 约 0.18s：镜头已经开始下移

![settle_half](../lab/_shots/settle_half.png)

### 落位：这一栋整体显现的常规位置

![settle_end](../lab/_shots/settle_end.png)

---

## 4. 我觉得别扭的地方

1. ~~切帧那一帧画面还是跳一下~~ **（已解决）** 第一稿让起点=玩家居中，实测 190px 的跳，
   比旧行为还大。现在起点=切帧前那一帧的 offset，切帧当帧逐位不动（S1 断言 `==`，
   截图 pre/cut 同列），跳的问题没有了。剩下的只是「切完镜头还会自己滑 64px」——
   这是为了让这一栋整体入画，属于设计意图，不算残留。
2. **0.45s 对「进屋」可能偏长。** 进屋时黑幕（`INTERIOR_FADE_TIME` = 0.15s）已经淡完了，
   而镜头还要再滑；出屋更明显（S7 是 122px 的落差，比切帧的 64px 大）。切帧（屋内）时这个时长是
   舒服的，进屋/出屋如果想要更快，可以把 `SETTLE_SEC` 拆成两个（我这次只留一个常量，
   按任务书要求「只调这一个数」）。
3. **过渡期这一栋整体在黑底上滑 64px**，滑的时候能看见整块黑边伸缩。不难看，但也不是「浑然一体」。
   如果以后不想要这个位移，唯一的替代是给屋内切帧补一层短黑幕（`world_view.gd` 不在白名单）。
4. **`_settle_anchor` 的 1px 阈值**：玩家在过渡里被推 4px 就取消（S4）。真人手抖/推车贴着墙
   蹭一两像素的时候，可能刚触发就被取消 —— 观感是「有时候平滑、有时候没有」，取决于帧序。
   这是任务书定的规则（>1.0px 就取消），我按规格实现了，但**这条在实际游玩里是「不确定性」的来源**。
5. **`SETTLE_MIN_PX = 3.0` 是我自己定的数**（任务书只说「落差很小就别过渡」）。
   取 3 是因为：整数化后的 offset 在这个游戏里最小可见变动是 1px，1~2px 的落差做完过渡反而
   像「抖了一下又停」。副作用是「2px 的落差」被直接吃掉——方向是对的，但阈值本身可以被质疑
   （比如想要严格「有落差就过渡」，把它改成 0.0 即可，不影响其余逻辑）。

## 5. 发现但没修的 bug（没顺手修）

1. **`CameraRig._process` 早于 `WorldView._process`，切帧那一帧拿到的是旧房子**：
   `refresh_interior()` 晚一帧才跑，所以进屋/切帧的第一帧 `interior_lot_rect()` 还是旧 lot，
   第二帧才变。这版靠「`settle_from = offset` + 同一帧认两次起点相同」把它吸收掉了（S1/S2 仍是绿的），
   **没有改 `world_view.gd` 去提前刷新**（在别人家里动时序风险太大，且白名单不许）。
2. **屋内切帧没有黑幕**（`world_view.gd:1614`）：`interior_alpha` 在屋里→屋里切换时不变，
   `_iv_curtain` 不会被拉起。这不是 bug（是有意的「硬切爽点」），但它是本任务所有位移敏感问题的根：
   任何镜头位移都直接暴露在玩家眼前。**建议在任务书里写清楚这一点**，否则下一个改镜头的人还会
   以为「反正有黑幕兜着」。
3. **`interior_dark_check` 在 headless 下会挂死**（卡在 `RenderingServer.frame_post_draw`），
   它的文件头写着「必须窗口模式跑」，但批量脚本里很容易忘了这个例外，这次我又 headless 跑了一次、
   挂死 2 分钟才发现。**建议给它加个 headless 早退分支**（如
   `if DisplayServer.get_name() == "headless": print("SKIP headless"); quit(0)`），
   这样它也能进 headless 批量。没改，因为不在白名单里。
4. **`_clamp()` 户外分支里的 `ceilf(target_pos.y + FOOT_Y - SAFE_BOTTOM)` 读的是「当前」`target_pos`**，
   而过渡收尾那一帧 `target_pos` 可能已经被 Main 更新过一次。这次没出问题（户外不触发过渡、
   S5 逐位相等），但这是 `_clamp()` 对 `target_pos` 的隐式依赖，属于以后容易踩的坑。