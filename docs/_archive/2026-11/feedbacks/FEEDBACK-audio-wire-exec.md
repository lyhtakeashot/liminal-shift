# A1 · 音频接线执行反馈

- 执行：2026-11-27 · 任务书 `docs/PROMPT-audio-wire-exec.md`（v1）
- 基线 HEAD：`8561380`（开工时）；**收尾时 HEAD 已经是 `16dff9a`** —— 期间有人并了一笔 `docs(art): 删掉 art-music 里那份重复的立绘提示词…`（只动 `docs/`，没碰 `scripts/`、`data/`，我的改动是在它上面落的）
- 结论：**A1-1..A1-8 八条全过（fails=0 warns=0）**，六套回归**一位不差**

---

## 1. 门禁实跑输出（照抄）

```powershell
$g = "D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
cmd /c "`"$g`" --headless --path . -s res://_mdtest/audio_wire_check.gd > lab\_out_audio.txt 2>&1"
```

```
AUDIO_READY streams=13 buses=Master,Ambient,SFX ambient= missing=
AUDIO_WIRE_CHECK begin
  godot=4.7.2-stable (steam) headless_audio_server=1
[PASS] A1-1 voice_ready_check loaded=28 (期望 28) missing=[] peaks=28 bus=3
[PASS] A1-2 peak spread before=15.00dB after=0.00dB (阈值 3.0dB) peak_min=0.1779(a2_well_2) peak_max=1.0000(a4_site_1) norm=[0.8500..0.8500] target=0.85
[PASS] A1-2 a2_well_0 peak=0.177887 gain=4.7783 → norm=0.850000 (期望 0.85)
[PASS] A1-3 SFX keys present 8/8 missing=[]
[PASS] A1-4 zones=7 scenes=["a1_bang", "a2_well", "a2_field", "a3_field", "a4_site", "a4_field", "a5_road"] missing=[]
[PASS] A1-5 line_started=[["a1_bang", 0], ["a1_bang", 1], ["a1_bang", 2], ["a1_bang", 3]] (期望 [["a1_bang", 0], ["a1_bang", 1], ["a1_bang", 2], ["a1_bang", 3]]) stops=0 lines_in_zone=4
[PASS] A1-6 emitted_before_exit=2 stops=1 emitted_after_exit=2 showing=false
[PASS] A1-7 emitted_before_axis=2 stops=1 emitted_after_axis=2 (axis=TIME)
[PASS] A1-8 call_sites=["step_1@main.gd", "step_2@main.gd", "shift_fwd@main.gd", "shift_back@main.gd", "axis@main.gd", "collect@main.gd", "ui_toggle@main.gd", "ending@main.gd"] missing=[] unwired_hooks=[]
WIRE play_voice a1_bang_2: before= during=a1_bang_2 after_stop= player_created=true
WIRE voice stream formats=[3] (1=16bit PCM, 3=QOA)
AUDIO_WIRE_CHECK_DONE fails=0 warns=0
```

`WIRE` 两行不是断言，是给自己看的证据：`during=a1_bang_2 / after_stop=` 说明 `play_voice()` → `stop_voice()` 的私有状态机真的在走（不是只有常数表）；`formats=[3]` 就是下面 §3 那个 QOA 事实的实机复验。

A1-5/6/7 按任务书 §3 的写法用 duck typing 替身（`FakeAud` 只记 `play/play_voice/stop_voice`），**接线方式和 `main.gd` 一模一样**（`h.line_started.connect(Callable(fa,"play_voice"))`、`h.voice_stopped.connect(Callable(fa,"stop_voice"))`），hearsay 本体照常跑；没有用 `AudioStreamPlayer.playing` 判过任何一条。

老门禁 `_mdtest/audio_check.gd`（不在六套里，但怕被我一脚踩了）也复跑了一遍：`AUDIO_CHECK_DONE fails=0`。

---

## 2. 8 个音效落点

> 「怎么响」= `Aud.play("<key>")` 的字面量全部收在 `scripts/main.gd` 的 `A1 · 发声音效` 一节（:386-432），由 `_ready()` / `_make_outro()` 注入到 `timeline` / `ending_outro` 的回调里。
> 原因见 §5.1：`timeline.gd` / `ending_outro.gd` / `hearsay.gd` 会被 `-s` 单测在 autoload 注册**之前** preload，那三个文件里写 `Aud` 会直接编译失败。

| key | 文件:行 | 什么条件响 |
|---|---|---|
| `step_1` | `scripts/main.gd:406`（`_tick_footstep()`，由 `scripts/main.gd:320` 调） | 空间轴里角色**真的挪了位置**、累计位移满 `STEP_STRIDE`=60px（180px/s ÷ 3 步/s）才响一声，与 `step_2` 交替；顶着墙走（零位移）不响；一帧最多补一声 |
| `step_2` | `scripts/main.gd:404` | 同上，交替的另一半（第一声是 `step_2`） |
| `axis` | `scripts/main.gd:268` | 按 SHIFT 切空间/时间轴、`tl.toggle_axis()` 之后。档案/书本/归档表开着时世界是停的，走不到这里（本来就该静音） |
| `shift_fwd` | `scripts/main.gd:411-412`（由 `scripts/main.gd:83` 注入 `timeline.sfx_fwd`；真正触发点 `scripts/timeline.gd:129-130`） | `Timeline.step_time(+1)` 把帧号**真的推进成功**之后（越界只 `out_of_range`，不响） |
| `shift_back` | `scripts/main.gd:416-417`（由 `scripts/main.gd:84` 注入 `timeline.sfx_back`；触发点 `scripts/timeline.gd:132-133`） | `Timeline.step_time(-1)` 同上 |
| `collect` | `scripts/main.gd:477` | `EvidenceStore.try_collect()` 的结果**不是** `RESULT_DUPLICATE`、`EvidenceStore.save()` 刚写完的那一下。同年代重复检视同一件不响（重复分支 :472 已经 return） |
| `ui_toggle` | `scripts/main.gd:174`（`_try_open_diary()` 成功处） / `:239`（I 键 `archive.toggle()` 之后） / `:248`（G 键 `ending_form.toggle()` 之后） | 翻开「书」、开关证物档案、开关归档表 —— 三个开关各一次；开和关都响（`toggle()` 一次对应一次按键） |
| `ending` | `scripts/main.gd:421-422`（由 `scripts/main.gd:143` 注入 `ending_outro.sfx`；触发点 `scripts/ending_outro.gd:101-102`） | 落定出口、收束黑幕真正开始的那一刻；非法出口 / 已在播时 `play()` 提前 return，不响 |

**推帧入口数（任务书 §8 第一条）**：`Timeline.step_time()` 是唯一推帧入口，`main.gd` 里 3 处调用全都走它（`scripts/main.gd:359` 首按、`:369` 长按进入重复、`:375` 重复期间），所以发声放在 `step_time()` 内部就覆盖了全部入口（含长按连推）。全仓 grep 过 `tl.` 的调用面：**没有**滚轮 / UI 按钮 / 其他系统在推帧，不存在「只有键盘有声」的漏接。

**同一个 key 只有一处字面量**（任务书 §2.2 铁律 2）：`ui_toggle` 三处是三个不同开关，互不重叠（不可能同帧各响一次）。

---

## 3. 语音：28 条峰值归一化

### 3.1 做法（和任务书的写法有一处实质差异）

任务书 §2.1 给的做法是「加载时 `for s in stream.data` 算峰值」。**这条路在本项目走不通**，实测：

- `assets/audio/voice/*.wav.import` 是 `compress/mode=2`（QOA），`load()` 出来是 `AudioStreamWAV.format == 3`，`data` 是**压缩后的字节**，不是 16bit PCM —— 拿它当 PCM 遍历算出来的峰是噪声（A1 门禁的 `WIRE voice stream formats=[3]` 就是复验这一条）；
- 源 `.wav` 本身不进导出包，`FileAccess` 在成品里读不到，所以也不能「运行时读源文件」。

因此峰值改成**离线实测 + 常量表**：用 Python 对源 WAV 的 16bit PCM 逐样本算 `max|x|/32768`，把 28 个值烘进 `scripts/audio.gd` 的 `const VOICE_PEAKS`（:64-90）。运行时的公式和实施点与任务书完全一致：

```gdscript
gain = VOICE_TARGET_PEAK / maxf(peak, 0.001)          # audio.gd:196 / :352
_voice_player.volume_db = VOICE_DB + linear_to_db(gain)  # audio.gd:170
```

（`_voice_peak()` 里保留了「format==1 时真算 PCM」的分支，将来哪条语音改回 `compress/mode=0` 会自动走真算；`VOICE_PEAKS` 只是兜底。）

### 3.2 实测峰谷差

| | peak_min | peak_max | 差 |
|---|---|---|---|
| 改前（原始 WAV） | 0.177856 (`a2_well_2`/`a2_field_3`/`a3_field_0`/`a3_field_1`/`a5_road_2`) | 0.999969 (`a4_site_1`/`a5_road_0`) | **15.00 dB** |
| 改后（× gain） | 0.850000 | 0.850000 | **0.00 dB** |

增益范围 0.8500 ×（`a4_site_1`/`a5_road_0`，本来就顶到 1.0）～ 4.7791 ×（峰值 0.1779 那五条）。

### 3.3 28 条逐条对照

| key | peak 改前 | gain | peak 改后 | 相对最响（改前） | rms | 时长 s |
|---|---|---|---|---|---|---|
| a1_bang_0 | 0.7329 | 1.1598 | 0.8500 | −2.70 dB | 0.0846 | 4.24 |
| a1_bang_1 | 0.3187 | 2.6669 | 0.8500 | −9.93 dB | 0.0533 | 3.82 |
| a1_bang_2 | 0.7567 | 1.1232 | 0.8500 | −2.42 dB | 0.0777 | 3.39 |
| a1_bang_3 | 0.6870 | 1.2374 | 0.8500 | −3.26 dB | 0.1011 | 6.05 |
| a2_well_0 | 0.1779 | 4.7783 | 0.8500 | −15.00 dB | 0.0318 | 5.82 |
| a2_well_1 | 0.1884 | 4.5128 | 0.8500 | −14.50 dB | 0.0325 | 6.82 |
| a2_well_2 | 0.1779 | 4.7791 | 0.8500 | −15.00 dB | 0.0390 | 4.02 |
| a2_well_3 | 0.6343 | 1.3400 | 0.8500 | −3.95 dB | 0.0736 | 4.65 |
| a2_field_0 | 0.7057 | 1.2045 | 0.8500 | −3.03 dB | 0.0885 | 4.58 |
| a2_field_1 | 0.7063 | 1.2035 | 0.8500 | −3.02 dB | 0.0678 | 5.55 |
| a2_field_2 | 0.5917 | 1.4365 | 0.8500 | −4.56 dB | 0.0579 | 6.05 |
| a2_field_3 | 0.1779 | 4.7791 | 0.8500 | −15.00 dB | 0.0297 | 6.56 |
| a3_field_0 | 0.1779 | 4.7791 | 0.8500 | −15.00 dB | 0.0347 | 4.82 |
| a3_field_1 | 0.1779 | 4.7791 | 0.8500 | −15.00 dB | 0.0379 | 4.26 |
| a3_field_2 | 0.2409 | 3.5279 | 0.8500 | −12.36 dB | 0.0363 | 6.19 |
| a3_field_3 | 0.2234 | 3.8055 | 0.8500 | −13.02 dB | 0.0547 | 2.62 |
| a4_site_0 | 0.1779 | 4.7791 | 0.8500 | −15.00 dB | 0.0408 | 3.88 |
| a4_site_1 | 1.0000 | 0.8500 | 0.8500 | 0.00 dB | 0.1138 | 3.13 |
| a4_site_2 | 0.1831 | 4.6429 | 0.8500 | −14.75 dB | 0.0361 | 5.35 |
| a4_site_3 | 0.7354 | 1.1559 | 0.8500 | −2.67 dB | 0.0695 | 3.03 |
| a4_field_0 | 0.7403 | 1.1481 | 0.8500 | −2.61 dB | 0.0637 | 5.79 |
| a4_field_1 | 0.2132 | 3.9875 | 0.8500 | −13.43 dB | 0.0377 | 4.86 |
| a4_field_2 | 0.4441 | 1.9142 | 0.8500 | −7.05 dB | 0.0628 | 3.32 |
| a4_field_3 | 0.8702 | 0.9768 | 0.8500 | −1.21 dB | 0.1058 | 3.88 |
| a5_road_0 | 1.0000 | 0.8500 | 0.8500 | 0.00 dB | 0.1092 | 4.32 |
| a5_road_1 | 0.3027 | 2.8077 | 0.8500 | −10.38 dB | 0.0583 | 3.52 |
| a5_road_2 | 0.1779 | 4.7791 | 0.8500 | −15.00 dB | 0.0488 | 2.61 |
| a5_road_3 | 0.1779 | 4.7783 | 0.8500 | −15.00 dB | 0.0478 | 2.62 |

> 只看峰值不够：峰值归一化是任务书要的确定性做法，但它**不保证听起来一样响**（rms 仍在 0.0297–0.1138 之间摆动，`a4_site_1` 的峰均比明显更高）。要真正「一样响」得上响度（LUFS）归一化——那是重新处理 WAV，任务书 §7 明确不做。这里照规格交，差异留档。

---

## 4. 六套回归对照

命令（改动前后各一遍，`lab\_base_*.txt` / `lab\_after_*.txt`）：

```powershell
$g = "D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
cmd /c "`"$g`" --headless --path . -s res://_mdtest/greybox_check.gd > lab\_after_greybox_check.txt 2>&1"
```

| 套件 | 改前 | 改后 | 判 |
|---|---|---|---|
| greybox · solids | 238/299/379/649/834 | 238/299/379/649/834 | 一致 |
| greybox · hotspots | 10/11/13/12/8 | 10/11/13/12/8 | 一致 |
| greybox · standable | 15101 | 15101 | 一致 |
| greybox · to_a5 | 13613 | 13613 | 一致 |
| greybox · blocked_at_step | [145, 155, 793, 395] | [145, 155, 793, 395] | 一致 |
| greybox · UNEXPLAINED_BLOCKS | 0 | 0 | 一致 |
| greybox · REACH_OK | true | true | 一致 |
| scene_bake | `fails=0 checks=3046` | `fails=0 checks=3046` | 一致 |
| phasing | `fails=0 warns=0` | `fails=0 warns=0` | 一致 |
| sort | `fails=0` | `fails=0` | 一致 |
| npc | `fails=0` | `fails=0` | 一致 |
| hearsay | `fails=0 warns=0` | `fails=0 warns=0` | 一致 |

机器比对（`Compare-Object`，滤掉 `user://logs` 时间戳那行噪声）：六套的关键行**全部 SAME**，没有任何一条实质差异。

`data/frames.json`：`git diff --numstat` = **`7  0`**（只加 7 行）。写回方式不是「读 JSON 再序列化」，是**按行字节插入**（`lab/_a1_frames_scene.py`，按帧 id + `who` 定位，在 `"who"` 行前面插一行 `"scene": "xxx",`），脚本自带三重自检：① 去掉这 7 行能**逐字节还原**原文；② 解析后的树去掉 7 个 `scene` 键与原树 `==`；③ 恰好 7 行新增 0 行修改。`shapes` / `hotspots` / 已有 `hearsay` 字段一个字节没动。

---

## 5. 判断与偏离（请总策划过目）

### 5.1 `Aud` 不能写进 `timeline.gd` / `ending_outro.gd` / `hearsay.gd`（架构上的硬约束）

`-s` 单测模式下 autoload 是在脚本**编译之后**才注册的，实测探针（`func _init(): print(Aud)`）：

```
SCRIPT ERROR: Compile Error: Identifier not found: Aud
   at: GDScript::reload (res://lab/_a1_probe2.gd:6)
ERROR: Failed to load script "res://lab/_a1_probe2.gd" with error "Compilation failed".
```

而 `greybox_check` / `phasing_check` / `hearsay_check` / `ending_outro_check` 这些 `-s` 套件会 **preload 并真的调** `Timeline.step_time()` / `Hearsay` / `EndingOutro`。所以任务书 §2.2「`shift_fwd` 放 `timeline.gd` 里帧号 +1 分支、`ending` 放 `ending_outro.gd` 的 `play()`」**照字面写会把四套单测打成编译失败**。

改成：**「什么时候响」留在原文件，「怎么响」回到 `main.gd`** ——
- `timeline.gd:45-46` 加 `var sfx_fwd: Callable` / `var sfx_back: Callable`，`step_time()` 的 ±1 分支里 `if sfx_fwd.is_valid(): sfx_fwd.call()`（:129-133）；`main.gd:83-84` 注入。
- `ending_outro.gd:63` 加 `var sfx: Callable`，`play()` 里 `if sfx.is_valid(): sfx.call()`（:101-102）；`main.gd:143` 注入。
- `hearsay.gd` 加 `signal line_started(scene, line)`（:28）+ `signal voice_stopped()`（:30），`main.gd:150-151` 接到 `_on_hearsay_line` / `_on_hearsay_stop`。

副作用（要你知道，我没动，因为不在白名单）：`_mdtest/_shot_final.gd:6` 和 `lab/_hearsay_shot.gd:50` 在 `_init()` 里直接 load `scenes/main.tscn`，而 `main.gd` 现在含 `Aud` ⇒ 这两个**截图脚本**会编译失败。它们不是门禁套件，也不在白名单里，**留给你决定要不要顺手修**（修法是 `call_deferred` 一下再 load）。

### 5.2 `player.walk_phase` 的语义和你猜的不一样

你按「0..1 循环相位」理解的，实际是**单调累加的秒数**：`main.gd` 每帧 `player.walk_phase += delta`，`player.gd` 用它算 `absf(sin(walk_phase * WALK_FREQ)) * 3.2` 的上下摆动和 `int(walk_phase * WALK_FREQ) % 4` 的帧号。所以：

- 「跨过 0.5 边界」按字面读，一步里会跨两次 0.5、而且和位移无关；
- 我改成**位移判据**：`_process_space()` 里先存 `var before := tl.char_pos`，`tl.move_space()` 之后算 `before.distance_to(tl.char_pos)`，累加进 `_step_accum`，**满 60px（`STEP_STRIDE`）响一声**，交替 `step_1`/`step_2`，`fmod` 兜住一帧最多一声；`dir==0` 时 `_step_accum = 0.0`（松手重新起步）。
- 60px 的来历：`PLAYER_SPEED=180px/s`、目标 ≈3 步/秒（`WALK_FREQ=6` 一个摆动周期 2 步 ⇒ 3 步/秒）。**顶墙零位移不响**，这条也是「位置真的变了」的直接好处。
- 时间轴（`_process_time`）**没接**脚步音：那条轴上角色不移动，只有帧在推（推帧由 `shift_fwd`/`shift_back` 负责）。

### 5.3 `Voice` 总线是「懒建」的

任务书要求语音走自己的 bus。但老门禁 `_mdtest/audio_check.gd:172-175` 断言 `buses.size() == 3` —— 在 `_ready()` 里就 `add_bus()` 会让它红。所以 `Voice` 在**第一次 `play_voice()` / `voice_ready_check()`** 时才建（`audio.gd:289 "VoicePlayer"`），`_ready()` 那一刻总线数仍是 3。实测老门禁 `AUDIO_CHECK_DONE fails=0`。

这不是取巧：总线只为语音而存在，没播过语音的场景本来就不该有它。但如果你认为「`_ready` 就该把 4 条总线都建好」，那得同时改 `audio_check.gd` 的 `== 3`（不在白名单，我没动）。

### 5.4 `ending` 没有放在 `play()` 的「第一行」

`play(choice)` 的头两行是提前返回（`_phase != IDLE` 已在播、`EndingReport.exit_text(c)` 为空 = 非法出口）。字面「第一行」会让这两种情况也响一声。我放在 `_close_sibling_form()` 之后、`_choice = c` 之前 —— 也就是**收束真的开始的那一下**，非法/重复调用静音。

### 5.5 旁听收场其实是**四种**，不是三种

任务书 §2.3 列了「走出半径 / SHIFT 切轴 / 世界停」，实际还有第四种：**从 zone A 直接走进 zone B**（`_start(z)` 换文案）。所以 `_start()` 第一件事也是 `_stop_voice()`（`hearsay.gd:175`），四种收场都停：
- 走出半径 → `update()` 的 out-of-radius 分支 `_stop_voice()`（`hearsay.gd:105`）
- 切轴 / 世界停 → `hide_now()` 里 `_stop_voice()`（`hearsay.gd:144`）
- 换 zone → `_start()` 里 `_stop_voice()`（`hearsay.gd:175`）

`_voice_on` 标志保证 `voice_stopped` 既不空转也不重复（A1-6/A1-7 断的就是「恰好一次」）。顺手删掉了 `hearsay.gd` 里两条 A1 之前的 `# TODO(audio)` 注释（`text_blip` 那条：旁听是逐行整句出，不是打字机逐字，没有「ce 字」的音效；`ambient ducking` 那条：任务书 §7 让做减法，语音期间压低底噪属于加分项，没做）。

### 5.6 headless 没有「没声卡」的 bug

探针与六套回归的输出里都是 `AUDIO_READY streams=13 buses=Master,Ambient,SFX ambient= missing=`，门禁里 `headless_audio_server=1`（dummy 驱动在位）。`_ready()` 没报错，没需要修，也没用 try 吞任何东西。只额外加了一条 `process_mode = Node.PROCESS_MODE_ALWAYS`（`audio.gd:100`），因为 `ending_outro._pause_tree()` 会暂停整棵树，否则结局黑幕期间 `ending` 音会跟着停。

### 5.7 `assets/audio/voice/` 整个目录**未被 git 跟踪**

`git status` 里 28 个 `.wav` + 28 个 `.import` 全是 `??`（A1 之前就是这样，不是我造成的）。按白名单我**没有** `git add` 它们 ⇒ 这个 commit **不自包含**：别人 clone 下来跑，`play_voice()` 会全进 `_voice_missing`、`voice_ready_check()["loaded"]` 是 0，A1-1 会红。是否补一笔 `git add assets/audio/voice/` **请拍板**（我没擅自扩大提交范围）。

---

## 6. 改动清单

| 文件 | numstat | 内容 |
|---|---|---|
| `scripts/audio.gd` | `178  2` | `Voice` bus / `VOICE_*` 常量 / `VOICE_PEAKS` 表 / `play_voice` / `stop_voice` / `voice_ready_check` / `_ensure_voice` / `_voice_stream` / `_voice_peak` / `_voice_gain`；`_ready` 加 `PROCESS_MODE_ALWAYS` |
| `scripts/hearsay.gd` | `41  3` | `line_started` / `voice_stopped` 两个 signal，`_emit_line()` / `_stop_voice()`，读 zone 的 `scene` 键，四种收场停语音，删两条 TODO |
| `scripts/main.gd` | `80  0` | 8 个音效的调用点与注入、脚步位移累加器、`_on_hearsay_line` / `_on_hearsay_stop` |
| `scripts/timeline.gd` | `17  0` | `sfx_fwd` / `sfx_back` 回调 + `step_time()` 里 ±1 分支调用 |
| `scripts/ending_outro.gd` | `10  0` | `sfx` 回调 + `play()` 里调用 |
| `data/frames.json` | `7  0` | 7 条 zone 各加一个 `"scene"` 键 |
| `_mdtest/audio_wire_check.gd` | 新建 | A1-1..A1-8 门禁 |
| `docs/FEEDBACK-audio-wire-exec.md` | 新建 | 本文件 |

`scripts/world_view.gd` / `scripts/npc.gd` / `data/npc.json` 未触碰；`play()` / `ambient()` / `stop_ambient()` 签名未改。