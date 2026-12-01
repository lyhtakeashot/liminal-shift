# 进门「抽搐」反馈（school / market）— 2026-12-01

用户实测：**学校（school）、超市（market）进门时会触发抽搐**。以下是探针实测的真因、改法与验证数字。

探针：`lab/_jitter_probe.gd`（窗口模式，真实移动进门，逐帧采 `player_pos / offset / interior_zoom / interior_house / _iv_t / _iv_curtain`）。
判「跳变」口径：单帧 `|Δoffset| > 12px`，或同一轴先增后减且幅度 ≥4px（`micro_flips` 只统计不判跳）。
运行：`godot --path . -s res://lab/_jitter_probe.gd`（headless 不行，`_iv_curtain` 要看渲染时序）。

## 真因（不是缩放过渡本身）

**认下 / 交出 lot 的那一帧，`camera_rig._clamp_offset()` 把 offset 一次性搬到新落点**——`_adopt_interior_limit()` 立刻换成 `_clamp_interior()` 的夹取目标，`_process` 同一帧就 `_apply()` 了。缩放 0.6s 是从下一帧才开始的缓动，跟这一下瞬时搬位是两件事：

| 场景 | 改前单帧最大位移 | 发生的帧 |
| --- | --- | --- |
| 学校北门 door (18,18) 往北进 | **28.4px** | 认下 lot 那一帧（z 从 1.0 起缓动，`_clamp_interior` 的 view 同时变大 ⇒ 夹取目标每帧都在动） |
| 学校东侧 gate 往西进 | **622.1px** | f15 认下 school 当帧 offset (1486,2312)→(864,2160)，742px 的落点差一帧走完 |
| 超市南侧 gate 往北进 | **371.7px** | f13 offset.y 868→496，被 `_iv_curtain`（97% 黑）挡住 |
| 超市西门 door (20,8) 往南进 | 0.26px | 无异常 |

所以用户说的「抽搐」= **一帧闪出整幅图量级的位移**，只是黑幕 0.15s 盖住了其中一部分；学校北门那次没盖全（幕布已经淡到 0.33），看着最像抽。缩放 0.6s 与黑幕 0.15s 的时间不匹配是次要因素——单独调它并不能消除那一下瞬时搬位（试过 0.6s smoothstep 插值：vis_jumps 反而 3→11、0→9，位移漏到幕布外更明显，已废弃）。

附带发现（**必须改 scripts/world_view.gd 才能修，本任务不动它**）：market 的 `门厅·材料区(hall)` / `营业大厅(shop)` 与 `施工通道(yard)` 之间夹着第 17 行没有房间 ⇒ 算「室内」，而 gate 格 'G' 也算室内，于是南门进门路径是 **室内 → 户外 → 室内** 连着翻转 3 次（f12 / f26 / f85），每翻一次就搬一次镜头；school 从东侧 gate 进（`操场 field` 算户外）同理。这段要靠修改 `_interior_cells_of()` 的房间分类（gate/通道格该算室内还是户外）来收敛，**属于 world_view 的职责**。

## 改法（只动 `scripts/camera_rig.gd`，+57/−15）

把「认下/交出 lot 那一帧的 `_clamp_offset()` 瞬时搬位」换成**限速逼近落点**：

- `const FRAME_STEP := 8.0`（每帧取景修正上限）、`FRAME_TELEPORT := 32.0`（一帧内玩家跳这么多 = 传送）、`FRAME_SNAP := 2000.0`（兜底直接落位）（`scripts/camera_rig.gd:124-129`）。
- `_process()` 开头做传送检测：`_teleport = target_pos.distance_to(_prev_target) > FRAME_TELEPORT`（`:179-181`）。
- 新 `_track_clamped(target, teleport)`（`:308-316`）：`want = _clamp(target)`；差值 ≤8px 或传送 ⇒ 逐位落定并 `_hold = false`；否则 `offset += d.normalized()*FRAME_STEP`。
- 常规空间轴分支（`:222-231`）：**先**认 lot（`_sync_interior_limit()` 只置 `_hold`，不再 `_clamp_offset()`），再在「门内 / 缩放过渡中 / 修正未完成」时走 `_track_clamped`，否则保持原来的 `offset.lerp(target, delta*FOLLOW) + _clamp_offset()`。
- `_start_axis_tween()` 清 `_hold`（切轴优先，避免残留修正把轴过渡拖慢）。

不取整（`-floor`）与黑幕时序都**没动**：`-floor` 的取整误差在缩放落定后是稳定的，跳变与它无关；黑幕串行化会改动 world_view。

## 验证

同一探针、同口径，改前 → 改后（a5_2026）：

| 场景 | jumps | max_step | micro_flips |
| --- | --- | --- | --- |
| school 北门 | 14 → **1** | 28.40 → **7.55** | 2 → 2 |
| school 东门 gate | 20 → **0** | 622.06 → **7.96** | 13 → 1 |
| market 南门 gate | 7 → **2** | 371.67 → **8.00** | 11 → 12 |
| market 西门 | 0 → 0 | 0.26 → 0.36 | 0 → 0 |

残留的 `jumps` 全部是 ≤7px 的方向掉头（market f27 `d=(0,7)`、f40 `d=(0,-5)`），不是位移跳变。残留 `vis_jumps`（7/3/0）是拉远缩放本身带来的画面中心漂移（school 最大 20.4px/帧），属「镜头在拉远」而非抽搐。

回归全绿：

- `_mdtest/camera_jitter_check.gd`（新增）`CAMERA_JITTER_DONE fails=0 checks=5`
- `camera_zoom_check` 13/0、`camera_axis_check` 8/0、`camera_check` 8/0
- `interior_check` ALL PASS、`interior_zone_check` 9/0、`interior_ring_check` 8/0
- greybox 逐位不变：`standable=9665 to_a5=8243 blocked_at_step=[145, 118, 768, 391] band=240/240`（`furniture_solid_check` 自检对 `lab/_greybox_baseline.txt` 一致）

## 遗留

1. **8px/帧的代价**：取景差大的门要滑一阵才到位——学校东门那个 734px 的落点差约 92 帧（1.5s），早期镜头会明显滞后于人物；北门 / 超市南门约 0.6~0.8s。若现场觉得「跟得太肉」，把 `FRAME_STEP` 提到 12~16 是安全区间（仍远小于改前的 372~742）。
2. **world_view 的 gate/通道分类**（上面那段三段翻转）没修，需要另开一条改动；改完再看 market 的 jumps 应能到 0。
3. 出屋时 `interior_zoom` 仍瞬时回 1.0（`_adopt_interior_limit` 原设计，黑幕 0.95 遮着），没改。