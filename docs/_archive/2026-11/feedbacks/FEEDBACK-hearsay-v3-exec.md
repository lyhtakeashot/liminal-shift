# H3 执行反馈 · 旁听字幕「一次一句 + 空格/左键推进 + 播放期间不走动」

任务书：`docs/PROMPT-hearsay-v3-exec.md`
执行者：h3-hearsay　　日期：2026-11-27　　仓库基线：`6c93526`（任务书签发）

结论：**H1–H9 全 PASS，`HEARSAY_CHECK_DONE fails=0 warns=0`；六套回归全绿，greybox 逐位不变。**

---

## 1. 改了什么

### 1.1 `scripts/hearsay.gd`（重写，412 → 531 行）

任务书 §3 的四态状态机落地为 `enum State { IDLE, PROMPT, LINE, WAIT }` + `var _state`，
替换掉旧的 `_showing` / `_prompt` 两个布尔（那两个表达不了「同一行里正在打字」和「打完了等按键」的区别）。

| 状态 | 含义 | 出状态的方式 |
|---|---|---|
| `IDLE` | 不在 zone 内 / 已收口 | — |
| `PROMPT` | 在半径内，只亮〔有人在说话〕按 E 听 | `interact()` → LINE(0) |
| `LINE(i)` | 第 i 行正在逐字出 + 配音第 i 条在响 | 字出完且配音播完 → WAIT(i)；`advance()` → 跳过本行直接 WAIT(i) |
| `WAIT(i)` | 第 i 行说完，等空格/点击 | `advance()` → LINE(i+1)，i 是最后一行则关闭 |

新增/改写的对外面（任务书 §6）：

- `is_open() -> bool`：LINE 或 WAIT；
- `advance() -> bool`：LINE→跳过本行进 WAIT（`_stop_voice()` + `_typewriter_done=true` + `_line_t=maxf(_line_t, LINE_TIME)`，当帧生效）；WAIT→下一行或收尾；两种都返回 `true`，其它状态返回 `false`（不消费按键）；
- `close() -> void`：播放期间关掉计 `COOLDOWN=1.5`；正常看完（推进过最后一行）走 `_finish()`，**不计冷却**；
- `state_name() -> String`：`"IDLE"/"PROMPT"/"LINE"/"WAIT"`；
- `drawn_line_count() -> int`：与 `_draw_lines()` 共用 `_visible_line_indices()`，供门禁证明「数据 4 行 / 画面 1 行」；
- `line_box_height() -> float`：`PAD_Y*2 + LINE_H = 52`；
- `is_showing()` 语义保持不变（= `is_open()`），旧调用点不用改。

渲染（任务书 §5）：`_draw_lines()` 只取 `_visible_line_indices()` 的第一个下标（`clampi(_line_i,0,size-1)`），
框宽 `BOX_W=520`、框高 52、下沿距底 `BOTTOM_GAP=40`；WAIT 态在右下角画 `▽ 空格 / 点击`
（`HINT_SIZE=14`、`COL_B`、无闪烁动画）；甲/乙前缀与 `COL_A/COL_B` 原样保留。

三种收口拆成三个函数，避免互相污染：
`_hard_reset()`（切轴/世界停/关掉：全清且 `_cool=0`）、`_soft_close()`（走出半径/换 zone：逻辑立刻关、画面留 0.25s 淡出）、`_finish()`（正常看完，不计冷却）。

**没有动**：`_world_paused()` 借 HUD 可见性判断暂停的口径、`_line_voice_active()` 的三道兜底（无配音 / 12s 超时 / 探针）、`_zone_at()`、`_ensure_data()`、台词与 zone 数据全部只读。

### 1.2 `scripts/main.gd`（+31 行，597 → 632）

在 E 分发包**之后**、`_process_space/_process_time` **之前**插入旁听输入分发与移动锁（现 291–317 行）：

```gdscript
var h_open := hearsay != null and bool(hearsay.call("is_open"))
var space_just := Input.is_action_just_pressed("ui_accept")
var click_now := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
if h_open:
    if Input.is_action_just_pressed("ui_cancel"):
        hearsay.call("close")                       # Esc 立刻关
    elif hearsay_continue_pressed(space_just, click_now, _left_down):
        hearsay.call("advance")                     # 空格 / 左键推进
_left_down = click_now

var move_locked := hearsay != null and bool(hearsay.call("is_open"))
if move_locked:
    player.walking = false
    _step_accum = 0.0; _step_active = false; _repeating = false; _hold_time = 0.0
    _phase_active = false; _phase_repeating = false; _phase_hold = 0.0
elif tl.axis == Timeline.Axis.SPACE:
    _process_space(delta)
else:
    _process_time(delta)
```

- **`move_locked` 在 advance/close 之后重算**：这一帧刚收口就立刻放行，不会「关掉后还得走一下才动」（任务书 §4）。
- 移动键被丢弃的同时清掉 `_step_*` / `_hold_time` / `_phase_*`：否则按住 WASD 听完整段，松开再走第一步会吃「连发」。
- 新增 `var _left_down := false`（第 64 行）做左键按下沿检测；
- 新增 `hearsay_continue_pressed(space_just, click_now, click_prev) -> bool`（判据 `space_just or (click_now and not click_prev)`），抽出来是为了门禁能直接验「空格/左键两条路径同一判据」（H4），而不是让测试去猜 `_process` 里的内联条件。

### 1.3 `_mdtest/hearsay_check.gd`（重写，561 → 约 470 行）

改为 `_init → call_deferred("_run") → await process_frame ×2`（等 `Aud` 等 autoload 注册）再 `load main.tscn`，
原因是 **H4/H6 必须拿到真 `main` 实例**（要 `player`、要 `Input`）。H1–H3/H5/H7/H8 用假 tl（不进树 ⇒ `hearsay._dt()` 固定 0.016，可复现）。

### 1.4 `_mdtest/audio_wire_check.gd`（只动 A1-5/6/7 + 文件头注释）

旧驱动 `for i in 240: h.update(tl)` 在「一次一句」下永远停在第 0 行，A1-5/6/7 三条断言必然红。
改成显式驱动：`while ...: if h.state_name() == "WAIT": h.advance() else: h.update(tl)`。
A1-5 的 `stops` 期望从 `0` 改成 `1`（见 §4 坑 3）。其余 A1-1/2/3/4/8、V3 一行未动。

---

## 2. H1–H9 实测输出

`HEARSAY_CHECK_DONE fails=0 warns=0`

| 门禁 | 结果 | 实测数字 |
|---|---|---|
| **H1** 进半径只 PROMPT、不自动开腔 | PASS | `7/7 zones PROMPT, 0 line_started (bad=0)`；每条 zone 站 200 帧，`state=PROMPT open=false line_started=0 stops=0` |
| **H2** 一次只画一行 | PASS | `7/7 zones: data 4 lines, drawn 1, box_h 52 (bad=0)`；进 WAIT 后 `drawn_wait=1` 仍为 1（七条 zone 全覆盖） |
| **H3** advance 语义 | PASS | E 后 `LINE(0)` 且 `line_started=1`；LINE(0) 上 advance → `WAIT(0)` + `voice_stopped=1` + `line_t=0.280`；WAIT(0) advance → `LINE(1)`；LINE(1) advance → `WAIT(1)` + `voice_stopped=2`；`line_started sequence = [0, 1]` |
| **H4** 空格 = 左键 | PASS | 判据 `space=true click_edge=true held=false idle=false`；第 1 步 `space: WAIT/0  click: WAIT/0`；第 2 步 `space: LINE/1  click: LINE/1`（state / `_line_i` / `_line_t` / `drawn_line_count` 全部一致） |
| **H5** 语音字幕一一对应不重叠 | PASS | `seq=[0, 1, 2, 3] ticks=[0, 126, 252, 378] deltas=[126, 126, 126] stops=1 closed=true`；假配音每条 2.0s = 125 次探针调用，最小间隔 126 帧 ≥ 100 帧阈值 ⇒ 上一句没播完不会出下一句 |
| **H6** 播放期间移动锁定 | PASS | 60 帧同时按住 WASD：`displacement = 0`，`open_frames=60/60`；`h.close()` 后 `walking=true moved=6.50px`（同一帧放行） |
| **H7** 最后一行 WAIT 再 advance → 关闭 | PASS | `closed=true state=IDLE last_ret=true cool=0.000 stops=1`，`4 lines started`；正常看完**不计冷却** |
| **H8** 走出半径 / 切轴 / 世界停 → 立刻关闭 | PASS | (a) 走出半径 `stops=1`、`IDLE`、`open=false`；(b) 切 TIME 轴 同上；(c) `hud.visible=false`（世界停）同上，且 `open_before=true` |
| **H9** 六套回归 + greybox 逐位不变 | PASS | npc / sort / asset_draw / phasing / scene_bake 各 `fails=0`；greybox `standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、`REACH_OK=true`、`UNEXPLAINED_BLOCKS=0` |

回归原始输出：`lab/_out_hear.txt`（hearsay）、`lab/_h3_{npc,sort,asset,phasing,bake,greybox}.txt`、`lab/_h3_audio.txt`。
`audio_wire_check`：`AUDIO_WIRE_CHECK_DONE fails=0 warns=0`，A1-5 `steps=76`、A1-6/A1-7 `stops=1` 且出半径/切轴后不再 emit。

---

## 3. 我没做到的 / 我不确定

1. **没有窗口模式目视复核排版**。headless 无渲染，WAIT 右下角 `▽ 空格 / 点击` 只验了「走的是 WAIT 分支、字号 14、COL_B、无动画」这几个代码事实，**没有截图证据**。同理，`draw_string` 单行不换行：如果某句台词宽度超过 `BOX_W - PAD_X*2 = 488px`，文字会画到框外。实测 28 句都短（最快的那句约 20 字 / 20px 字号 ≈ 400px），但**没有断言兜底**，改文案后可能溢出。
2. **左键判定是轮询不是事件**：`Input.is_mouse_button_pressed` 每帧采样 + `_left_down` 边沿。按住左键把鼠标拖出窗口再松开，`_left_down` 会残留到下一帧才被纠正（那时 `click_now=false` 直接归零，不会误触发，但严格说不是事件级可靠）。
3. **E 与空格的分工是我按任务书推的**：播放期间 E = 关掉（不推进），空格/左键 = 推进。任务书 §3 明确这么写，但「玩家可能以为 E 也是继续」——这属于交互口味，没做。
4. **`_cool` 的语义**：任务书只说「播放期间走开/关掉要计冷却，正常看完不计」。我实现成 `close()` 与「走出半径时 `is_open()`」两处计冷却；另外「换 zone 时正在播」也计（沿用 H1 的旧行为）。这条任务书没点名，属我保留的旧语义。
5. **VOICE_MAX=12s 的兜底没被 H5 覆盖**：H5 的假配音只有 2s。真配音最长 4.55s（`a2_field_3`），离 12s 还很远，所以这条兜底实际上只有探针异常时才会触发。
6. H9 读的是**落盘输出文件**而不是在本脚本里重跑六套（重跑一次 greybox 要几分钟，嵌进门禁不现实）。文件缺失时记 WARN 不算 FAIL，所以**必须在跑 hearsay_check 之前先跑那六套**，否则 H9 会静默降级成 6 条 WARN —— 这条依赖关系写进了文件头注释。

---

## 4. 踩到的坑（下一次别重复）

1. **旧门禁的驱动方式全部失效**。`for i in 240: h.update(tl)` 这种「等 N 帧看自动播完」的写法在「一次一句」下只会停在第 0 行 → A1-5/6/7 三条会假红。「等第 2 行出现」的循环必须显式 `advance()`。
2. **H6 不能靠 `tl.index = 0` 换帧**：`load_frames()` 落在 `start_frame`（A5），直接改 `index` 世界不跟着换（`lab/_hearsay_shot.gd` 里已记过这条）。改成「用当前帧自带的第一个 zone」，实测落在 `a5_2026` 路口 `(2048,1664)`（radius 96），不切帧也能验移动锁。
3. **正常看完最后一行也要发 `voice_stopped`**。`_finish()` 走 `_hard_reset()` → `_stop_voice()`，否则最后一句配音会在框关掉后继续响（VOICE_MAX 超时那种情况尤其）。后果：A1-5 的 `stops` 期望必须从 `0` 改成 `1`。这不是「顺手多停一次」，是收尾必须掐声。
4. **`Hearsay.LINE_TIME` 跨脚本读常量不可靠**（`preload` 的脚本常量不一定能当成员访问），门禁里写死契约值 `0.28`。
5. **`edit` 的 `old_string` 漏掉行首 tab** 会把缩进搬歪（我改 `main.gd` 的 E 分发块时撞了一次，靠随后 `read` 复核才发现）。改完必须读回来确认缩进。
6. **沙箱里 Godot 起不来 `user://logs`**：每次跑都会打 `ERROR: Failed to open 'user://logs/godot.log'` + `Failed to read the root certificate store`，与本次改动无关（`%APPDATA%` 不可写），headless 结果不受影响。别把它当成立即失败。
7. `-s` 脚本里 `Hearsay.new()` 不进树也能跑（`_dt()` 返回 0.016、`_world_paused()` 因 `get_parent()==null` 返回 false），但**不会触发 `_ready()`**，所以 `_ensure_data()` 必须由 `update()` 兜住 —— 这条老约定没变。