# 反馈：屋内切帧的镜头落位过渡（cam-settle，2026-11-29）

任务书 `docs/PROMPT-cam-settle-exec.md`。只改 `scripts/camera_rig.gd`（+124 / −12），
新增 `_mdtest/camera_settle_check.gd`（门禁 S1–S8）与 `lab/_settle_shot.gd`（三连拍）。
`scripts/main.gd`、`scripts/world_view.gd`、`data/**`、`assets/**` 一个字没动。

---

## 1. 改了什么、为什么这样改

### 1.1 病灶

`_clamp()` 的输入（`player_centered`）在切帧那一刻没变，**但夹取矩形（这一栋的 lot）变了**，
于是 `offset` 被从「a2 的 lot 中心」直接搬到「a3 的 lot 中心」——整屏平移，
而玩家世界坐标一格没动。观感就是「主角瞬移」，跟本作「位置不动、时间在动」正面冲突。

实测（磨坊，A2 1951 → A3 1976）：lot 从 576×416 变 576×544，`offset.y` 一帧内 360 → 424。
磨坊两轴都塞得下视口，所以镜头恒定钉在 lot 中心，这一跳是**纯跳、连缓动都没有**。

### 1.2 修法（`scripts/camera_rig.gd`）

新增一段状态机，`_process` 只在最前面插入三步，**常规逻辑那 5 行逐字未变**：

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

新增成员：`const SETTLE_SEC := 0.45`、`settle_t`（<0 非过渡）、`settle_from`、`settle_to`、
`_settle_anchor`、`_settle_fresh`（进入那一帧 offset 直接钉住、不步进）、`_last_frame_id`、
`_frame_id_known`。

触发检测 `_detect_settle()`：

| 条件 | 含义 |
|---|---|
| `_read_interior_limit() != interior_limit` | 进屋 / 出屋 |
| `WorldView.frame.id` 变了 **且** 当前 `interior_limit.size.x > 0` | 屋内切帧（lot 可能变、也可能没变） |

命中时：`settle_from = target_pos - VIEWPORT*0.5`（**不夹取**，lot 比视口小时允许为负）、
`settle_to = _clamp(settle_from)`、`settle_t = 0`、`_settle_fresh = true`。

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
- 取 0.45 而不是 0.4：A3 磨坊这种 50px 的小落差，0.4s 已经开始显得「拖沓」（smoothstep 中段很慢）。
- **这是一个体验参数，只调这一个数**，其余不用动。代码里已就地标明。

### 1.4 已知的时序差（故意不特殊处理）

子节点 `_process` 晚于父节点 `Main`，`WorldView.refresh_interior()` 又晚于 `CameraRig._process`，
所以**切帧那一帧读到的 `interior_house` 还是上一帧的房子**（旧 lot）。下一帧 lot 真变了会再触发一次。
两次的 `settle_from` 完全相同（玩家没动），所以观感上就是一次过渡，这里不做特殊处理，已在代码注释里交代。

`_mdtest/camera_settle_check.gd` 里 `world.call("refresh_interior")` 是**手工替 WorldView 补的那一帧**
（真实游戏里由 `WorldView._process` 做），所以门禁里只触发一次。

---

## 2. 八条门禁 + 另外八套的原始输出

### 2.1 `_mdtest/camera_settle_check.gd`（headless）

```
SETTLE_SEC=0.45 FOLLOW=9.0 VIEW=(1280.0, 720.0) WORLD=(4800.0, 3600.0)
S1_LOTS a2=[P: (1536.0, 512.0), S: (576.0, 416.0)] a3=[P: (1536.0, 512.0), S: (576.0, 544.0)] pre_offset=(1184.0, 360.0) frame=a3_1976
PASS S1  CUT_FIRST_FRAME player_screen=(640.0, 360.0) offset=(1150.0, 440.0) settle_t=0.000
PASS S3  MONOTONIC start=50.0px seq=[50.0, 49.8, 49.22, 48.29, 47.03, 45.49, 43.69, 41.66, 39.43, 37.04, 34.5, 31.87, 29.15, 26.39, 23.61, 20.85, 18.13, 15.5, 12.96, 10.57, 8.34, 6.31, 4.51, 2.97, 1.71, 0.78, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
PASS S2  SETTLED offset=(1184.0, 424.0) clamp(player_centered)=(1184.0, 424.0) lot=[P: (1536.0, 512.0), S: (576.0, 544.0)] settle_t=-1.00
S2_STATE settle_from=(1150.0, 440.0) settle_to=(1184.0, 424.0) player_centered=(1150.0, 440.0)
PASS S6  TARGET_NO_WORLD_MOVE pre=(1790.0, 800.0) post=(1790.0, 800.0) dist=0.000000000
PASS S7  ENTER before_inside=false offset_out=(1150.0, 640.0) first_frame_screen=(640.0, 360.0) settle_t=0.00 → offset=(1184.0, 424.0) clamp=(1184.0, 424.0) lot=[P: (1536.0, 512.0), S: (576.0, 544.0)] interior=mill_a3
PASS S5  OUTDOOR_FRAME before=(1760.0, 1440.0) after=(1760.0, 1440.0) bitwise_equal=true settle_before=-1.0 settle_after=-1.0 frame=a2_1951 interior=
PASS S4  CANCEL pre=(2500.0, 496.0) trigger_offset=(2500.0, 520.0)(settle_t=0.000) → mid=(2500.0, 519.6245) → push+4px → (2500.6, 496.0)(settle_t=-1.0) settle_to=(2504.0, 496.0) dist 27.62→3.40
PASS S8  TIME_MODE settle_t_at_cut=0.00 frozen0=(1184.0, 360.0) frozen_after=(1184.0, 424.0) offset=(1184.0, 424.0) settled=(1184.0, 424.0)
CAMERA_SETTLE_DONE fails=0 checks=8
```

场景选取（都是实测坐标，不是估的）：

- S1/S2/S3/S6 走 a2 1951 → a3 1976（磨坊，lot 576×416 → 576×544），`main._step_time(1)` 真实入口；
- S7 院子 (1790,1000) → 屋内 (1790,800)；
- S5 户外 (2400,1800) 切 a1 → a2，逐位相等；
- S4 用 market（lot 1344×896 > 视口，镜头能真的滑）第 3 帧后推玩家 +4px；
- S8 先进时间轴再切帧，验 `frozen_offset` 跟着落定。

S3 的距离序列是 50 → 0（起点 50px 就是 `settle_from` 与 `settle_to` 的曼哈顿距离），
27 帧走完，之后一直是 0；全程没有一步回弹。

### 2.2 另外八套（末行）

```
camera       CAMERA_CHECK_DONE fails=0
camera_band  RESULT checks=32 FAILS=0
interior     RESULT: ALL PASS
interior_dark INTERIOR_DARK_DONE fails=0          （必须窗口模式，headless 下卡在 frame_post_draw）
greybox      REACH_OK=true (期望 true：卡点全部可解释)
             REACH_MAP={ "standable": 9665, "to_a5": 8237, "blocked_at_step": [145, 118, 768, 397], "band_total": 240, "band_full": 240, "band_ratio": "100%", "ratio": "85%" }
scene_bake   SCENE_BAKE_CHECK_DONE fails=0 checks=3064
phasing      PHASING_CHECK_DONE fails=0 warns=0
door_walk    DOOR_WALK_DONE fails=0 checks=68 doors=103
```

`greybox` 的 `REACH_MAP` 与改前**逐位一致**（standable 9665 / to_a5 8237 /
blocked_at_step [145,118,768,397] / band 240/240），户外行为没有被动到。

`interior_dark` 全项 PASS（O1 0.0 / O2 drop 103.3 / O4 0.0 / O6 cam_mid=(1824,784) 在 lot 内 /
O3 0.0 / O7 moved=0.0000 / O5 9 帧 / O5b 0.99 / O8 暗龛在屋体）：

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

## 3. 三张截图（窗口模式，`lab/_settle_shot.gd`）

> `lab/` 是 scratch 目录，`.gitignore` 里 `lab/*` 只放行 `*.py` / `*.cmd` / `*.json` / `*.md`
> （`lab/_shots/` 也整个被排除）。所以**脚本和三张图不入库**，留在工作区，随时可重出：
> `cmd /c "lab\_shot.cmd lab\_out_settle_shot.txt --path . -s res://lab/_settle_shot.gd"`

同一段过渡的三个瞬间，站位 (1650,800) —— 磨坊屋内**唯一**在 a2 与 a3 两帧都 `solid_free()`
的候选点。a3 的 lot 576×544 两轴都塞得下视口 ⇒ 镜头恒定落在 (1184,424)：

| 之前（a2 钉在 (1184,360)） | 0ms 切帧 | 约 0.2s | 落位 |
|---|---|---|---|
| 玩家屏幕 x ≈ 466 | **640（正中）** | 568 | 466 |

`SHOT cam_a2=(1149.076, 376.0571) t0=(1010.0, 440.0) t0.2=(1082.56, 433.3279) end=(1184.0, 424.0) settle_t=-1.00 house=mill_a3 phasing=false`

### 切帧瞬间：玩家正好在屏幕正中

![settle_0ms](../lab/_shots/settle_0ms.png)

### 约 0.2s（k = 0.44，smoothstep 已走 42%）

![settle_half](../lab/_shots/settle_half.png)

### 落位：这一栋整体显现的常规位置，玩家回到自己的位置

![settle_end](../lab/_shots/settle_end.png)

---

## 4. 我觉得别扭的地方

1. **切帧那一帧，画面还是「跳」一下 —— 只是跳的目标换了。** 现在不是跳到 a3 的 lot 中心，
   而是跳到「玩家居中」。实测这一跳（a2 的 (1149,376) → 玩家居中的 (1010,440)）有 190px，
   **比旧行为切帧时的 64px 还大**。之所以认为这样更好：旧的那一跳之后玩家再没动、屏上玩家
   停在 (466,376)；现在玩家先在正中，再顺着 50px 漂到 (466,376)，「谁在动」的读法变了
   （旧：整个世界瞬间平移；新：镜头为了让你看清这一栋而挪开）。但**如果用户要的是「切帧那一帧
   完全不许有位移」**，这个方案不够 —— 那需要先淡出再淡入（黑幕兜住），不是一个常量能解决的。
2. **0.45s 对「进屋」可能偏长。** 进屋时黑幕（`INTERIOR_FADE_TIME` = 0.15s）已经淡完了，
   而镜头还要再滑 0.3s；出屋更明显。切帧（屋内）时这个时长是舒服的，进屋/出屋如果想要更快，
   可以把 `SETTLE_SEC` 拆成两个（我这次只留一个常量，按任务书要求「只调这一个数」）。
3. **过渡期房子边缘在屏幕上滑过**（截图的 0ms → end，这一栋整体横移 174px、纵移 16px）。
   黑底 + 硬边，滑的时候能看见整块黑边伸缩。不难看，但也不是「浑然一体」。
4. **`_settle_anchor` 的 1px 阈值**：玩家在过渡里被推 4px 就取消（S4）。真人手抖/推车贴着墙
   蹭一两像素的时候，可能刚触发就被取消 —— 观感是「有时候平滑、有时候没有」，取决于帧序。
   这是任务书定的规则（>1.0px 就取消），我按规格实现了，但**这条在实际游玩里是「不确定性」的来源**。

## 5. 发现但没修的 bug（没顺手修）

1. **`CameraRig._process` 早于 `WorldView._process`，切帧那一帧拿到的是旧房子**：
   `refresh_interior()` 晚一帧才跑，所以进屋/切帧的第一帧 `interior_lot_rect()` 还是旧 lot，
   第二帧才变。我这边靠「同一帧认两次、`settle_from` 两次相同」把它吸收掉了（S1/S2 仍是绿的），
   **没有改 `world_view.gd` 去提前刷新**（在别人家里动时序风险太大，且白名单不许）。
2. **`interior_dark_check` 在 headless 下会挂死**（卡在 `RenderingServer.frame_post_draw`），
   它的文件头写着「必须窗口模式跑」，但批量脚本里很容易忘了加 `--headless` 的例外，
   这次我就是先 headless 跑、挂死 10 分钟才发现。**建议给它加个 headless 早退分支**（如
   `if DisplayServer.get_name() == "headless": print("SKIP headless"); quit(0)`），
   这样它也能进 headless 批量。没改，因为不在白名单里。
3. **`_clamp()` 户外分支里的 `ceilf(target_pos.y + FOOT_Y - SAFE_BOTTOM)` 读的是「当前」`target_pos`**，
   而过渡收尾那一帧 `target_pos` 可能已经被 Main 更新过一次。这次没出问题（户外不触发过渡、
   S5 逐位相等），但这是 `_clamp()` 对 `target_pos` 的隐式依赖，属于以后容易踩的坑。