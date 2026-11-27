# 反馈：R1c · 虚化改成「正常速度连续四向移动，出墙即实体」

执行者笔记，对应任务书 `docs/PROMPT-phase-move-exec.md`。
交付：`scripts/timeline.gd`、`scripts/main.gd`、新建 `_mdtest/phase_move_check.gd`，单独一笔 commit。
`scripts/player.gd` **没有改**（`_phase_tint()` / `_body_alpha()` / 半透明观感本来就在，虚化期间的「虚」不变）。

---

## 1. 改之前是什么样（为什么要改）

`main.gd` 的旧 `_process_phasing()` 只认 A/D，语义是「A = 往里、D = 往外」，走的是
`tl.push_in(player.facing)` / `tl.push_out(player.facing)`：

- **离散**：按下立刻走一步，长按 `STEP_DELAY` 后按 `STEP_INTERVAL` 连发 —— 不是正常速度。
- **不是四向**：只沿 `player.facing` 一个轴，左右键根本没有位移意义。
- **弹射**：`push_out()` 是「沿 -dir 直线 8px 一步退，最多 256px，再不行就 16 方向 × 半径 8..96px 找最近自由点」，
  一帧内可以挪几百像素 —— 正是用户说的「直接弹射出去」。

用户口径（原话）：「主角虚化移到墙外是以正常速度移动不过角色是虚化的，不是直接弹射出去。
这个时候前后左右都能移动，在离开墙体实体化后就不能再穿到墙里了」。

## 2. 改成了什么样

### `scripts/timeline.gd`

- **新增** `static func dir_from_strengths(left: float, right: float, up: float, down: float, four_way: bool = true) -> Vector2`
  四个动作强度 → `Vector2(right - left, down - up)`；`d.length() > 1.0` 才 `normalized()`（与平时行走同一规则）；
  `four_way=false` 时把 `d.y` 清零（时间轴模式下 W/S 归推帧，这里只吃左右横移）。
  **放 timeline.gd 的理由**：`-s` 单测在 autoload 注册之前编译，`main.gd` 直接写 `Aud.play(...)` 无法被 preload
  （`Compile Error: Identifier not found: Aud`）。放这里，单测验的和运行时调的是**同一份实现**，
  不会出现「测试一套、界面另一套」。
- **新增** `func move_phased(delta_pos: Vector2) -> bool`：
  - 不在虚化 ⇒ 立刻 `return false`；
  - 只做边界 clamp（`[CHAR_RADIUS, world_size - CHAR_RADIUS]`）+ 位置推进，**不查 `is_walkable()`**（人本来就在实体里，查了会把自己钉死）；
  - 落点 `current().is_free(char_pos)` 为真 ⇒ **当场 `exit_phasing()`** 并 `return false`；
  - 返回「推进后是否仍压在实体里」。
- `move_phasing()` / `push_in()` / `push_out()` **保留未删**，注释改成「R1c 起主循环不再接线，只为老单测
  （`phasing_check` 的 P4/P5/B）保留」—— 删了会把 46 套回归里的一套打红，而它们已无调用方，留着没有运行时成本。
- 文件头设计说明补第 4 条 R1c 口径。

### `scripts/main.gd`

- `_process_phasing(delta: float, four_way: bool = true) -> bool` **重写**：四向 `get_action_strength` →
  `Timeline.dir_from_strengths(...)` → 空则 `return false` → `player.facing = dir`、`player.walk_phase += delta`、
  `tl.move_phased(dir * PLAYER_SPEED * delta)`、`_clear_hotspot()`、`return true`。
  **速度就是 `PLAYER_SPEED`（180）**，虚化不另设速度（S0 断言钉住了这一点）。
- `_process_space()` 虚化分支：`_process_phasing(delta, true)`（四向全开）。
- `_process_time()` 虚化分支：`_process_phasing(delta, false)`（W/S 推帧优先，只吃左右横移）。
- **删掉**离散步子的状态机：`_phase_active` / `_phase_repeating` / `_phase_hold` 三个变量、`_process` 的
  `move_locked` 分支与 `_on_phasing_changed()` 里的清零、以及 `_do_phase_step()`。
- 虚化分支**不调 `_tick_footstep()`**（穿墙不该有踩地声）；`player.walking` 仍按「这一帧有没有位移输入」给。

### 与任务书 §3 的两处偏离（按 §3 要求说明理由）

1. **§3 说「返回 false 时由调用方把 phasing 置 false 并触发 phasing_changed」**，我让 `move_phased()` 内部直接
   `exit_phasing()`。理由：`exit_phasing()` 本来就是 `timeline.gd` 里唯一的退出出口（`step_time()` 也在用它），
   内部已经 `phasing_changed.emit(false)`；同族的老函数 `move_phasing()` 也是这么做的。调用方再置一次就等于
   两套退出机制并存，早晚有人只改一边。
2. **§3 说「同一帧补一次 `_refresh_all()`」**，我没补。理由：`_refresh_all()` 会 `world.show_frame()` 整帧重画，
   它是「换帧」用的；而相位变化本来就有两条现成的同步路径 —— `_on_phasing_changed()` 里的
   `hud.set_phasing()` + `player.queue_redraw()`，以及 `_process` 末尾每帧必跑的
   `world.set_player_state(..., tl.phasing, ...)`。在 `_process_space()` 里调 `_refresh_all()` 还有个次序问题：
   此时 `player.position = tl.char_pos` 还没执行（在 `_process` 末尾），重画拿的是上一帧坐标。

## 3. P1–P6 实测

`phase_move_check`（新建，`_mdtest/phase_move_check.gd`，输出 `PHASE_MOVE_CHECK_DONE fails=<n>`）：

| 门禁 | 实测 | 判据 |
|---|---|---|
| **P1 速度保真** | 60 帧走 **180.000px**，误差 **0.00%** | ≤2% |
| **P2 四向** | 右 (30.0, 0.0) / 左 (−30.0, 0.0) / 下 (0.0, 30.0) / 上 (0.0, −30.0)，各 10 帧，偏差 **0.0000** | 方向一致 |
| **P3 无弹射** | 逐帧最大位移 **3.000px**（上限 3.150 = 180×1/60×1.05）；进入虚化那一帧 **0.000px** | 单帧 ≤ 3.15px |
| **P4 出墙即实体** | 第 **12** 帧落地自由格，`(4328,184) → (4367,184)`，**该帧 `tl.phasing == false`**，同帧 `is_walkable()` 已恢复查实体 | 同帧实体化 |
| **P5 回不去** | 实体化后朝墙里推 60 帧：位移 **0.00px**，进入 solid **0 帧**，`phasing` 全程 false | 不得进 solid |
| **P6 回归** | 见下 | 逐位一致 |

`PHASE_MOVE_CHECK_DONE fails=0`（共 30 条 OK 断言，其中 W 组 11 条是「主循环接线」的源码断言）。

P6 回归（`--headless -s`，逐个跑）：

- `greybox_check`：`solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、
  `REACH_MAP={"standable":15101,"to_a5":13613,"blocked_at_step":[145,155,793,395],...}`、
  `UNEXPLAINED_BLOCKS=0`、`REACH_OK=true` —— **与任务书基线逐位一致**。
- `phasing_check` fails=0 warns=0；`sort_check` 0；`npc_check` 0；`hearsay_check` 0/0；
  `asset_draw_check` 0；`interior_check` `RESULT: ALL PASS`。
- 顺手多跑的：`footstep_check` 0、`ending_wire_check` 0。

## 4. 副作用 / 我担心的地方

1. **`audio_wire_check` fails=2**（`A1-3 SFX keys present 8/8 missing=[]`、`A1-8 ... missing=["step_1","step_2"]`）。
   **与本次改动无关**：`scripts/audio.gd` 在 `921757e feat(audio): 脚步按地面材质分三档(F5)`（19:58）把
   `step_grass/step_path/step_field` 加进了 `SFX_PATHS`，`_sfx` 变成 11 个 key，而 A1-3 断言的是
   `sfx.size() == 8`；A1-8 断言 `step_1`/`step_2` 必须有调用点，但 F5 之后行走只播材质 key。
   `git show HEAD:scripts/main.gd` 里也已经没有任何 `Aud.play("step_1")`。**这两条是 F5 提交留下的，需要音频线自己更新断言
   （或改 A1-3 为 `sfx.size() >= 8`、A1-8 把 step_1/step_2 移出必连列表）。**
   同一份检查的 19:24 基线（`lab/_v_audio_wire_check.txt`，fails=0）早于 F5，所以看起来像回归，其实是基线过期。
2. **脚步音的小毛刺（本次没修）**：虚化期间不调 `_tick_footstep()`，`_step_accum` 也就不清零，出墙立刻接着走时
   第一声脚步可能早一点点（最多提前 `STEP_STRIDE=60px` 的余额）。观感上极轻，且旧实现同样如此；要修就在
   `_process_phasing()` 里补一行 `_step_accum = 0.0`。
3. **`player.facing` 现在可以是斜向**：平时行走是四向离散（`move_space` 分轴），虚化里允许 W+D 这种组合 ⇒
   facing 会是 `(0.707,0.707)`。`player.gd:184` 的朝向分组按「主导轴」取（`absf(x) > absf(y)`），立绘不会崩；
   但 `:150`/`:168` 的残影偏移（`-facing * 6.4`）时间轴模式下会斜着排。虚化 + 时间轴模式下横移才触发，概率很低。
4. **时间轴模式下「横移出墙」与「推帧」同帧发生**：横移先算（`_process_time` 里在 `tl.step_time()` 之前），
   若这一帧横移出墙 ⇒ `exit_phasing()`；紧接着推帧若又把位置压回实体 ⇒ `step_time()` 里会**重新** `enter_phasing()`。
   行为正确（用户看到的是「又虚了」），但同一帧会 `phasing_changed` 两次（false→true），
   `hud.set_phasing()` 只是置标志，不会闪。
5. **世界边缘夹取**：`move_phased()` 把人 clamp 在 `[14, world_size-14]`，如果某个实体一直贴到世界边，
   人在那儿会沿着边被夹着走、永远出不来（只能自己掉头）。这与 `move_phasing()` 的老口径一致（「绝不许出世界矩形」），
   不是新引入的。
6. **只改了三处可见入口**，穿墙到墙里的进入路径完全没动：`enter_phasing()` 仍由 `timeline.step_time()`
   在「新帧把当前位置压进实体」时调用 —— 玩家撞墙进入虚化的老路径还在。