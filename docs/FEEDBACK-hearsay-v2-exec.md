# H2 · 旁听改造执行反馈（hearsay v2）

任务书：`docs/PROMPT-hearsay-v2-exec.md`
日期：2026-11-27
执行者：子智能体 `h2-hearsay`

用户原话（试玩）：**「旁听的功能有问题在按交互键触发前就开始说了，而且是多个声音一起触发，语音音频有明显的ai标识的嘟嘟声，音频方面都需要重新生成。」**

## 0. 一句话结论

三件事全部完成，V1–V5 全绿：

| 项 | 结果 |
|---|---|
| ① 触发改按键 | 进半径只出提示 `〔有人在说话〕按 E 听`，**不自动开腔**；按 E 开腔，再按 E / 走出半径停 |
| ② 节奏改语音驱动 | 一行配音播完才出下一行（真的播放状态，不是估算）；三条兜底齐全 |
| ③ 语音导入改无损 | 28 条 `compress/mode` 2(QOA)→0(PCM)，重导入后 `fmt` 全 = 1 |
| 包体 | **+4,423,328 B（+4.22 MiB / +4.42 MB）** |
| 回归 | 11 套 0 挂；greybox 逐位不变 |

「多个声音一起触发」已确认是**真 bug 且已修**：旧逻辑每行固定 0.28s 往下推，4.2s 的配音在第 4 行已经开始时还在响，`Aud.play_voice()` 互相 `stop()` ⇒ 听到的是四句开头糊在一起。现在第 1 句真的播了 **4.24s** 才有第 2 行（实机实测，见 §3 V5）。

## 1. 触发改按键

**`scripts/hearsay.gd`**（343 行）

- `const PROMPT_TEXT := "〔有人在说话〕按 E 听"`（`scripts/hearsay.gd:51`）。
- `update(tl)`（`scripts/hearsay.gd:98`）进半径**只登记** `_inside_key` / `_zone`，不再 `_start()`；出半径时才 `_showing=false; _cool=COOLDOWN; _stop_voice()`。
- `_showing` 语义收窄成「正在逐行出字（说话）」；新增 `_prompt`（此刻该不该亮提示）/ `_prompt_hold`（淡出期间还要画）。
- 新 API：`wants_interact()`（`scripts/hearsay.gd:140`，= 在播 or 提示中）、`interact()`（`scripts/hearsay.gd:146`，在播→`hide_now()` 并返回 true；否则提示+在圈内→`_start()`）、`is_prompting()`（`scripts/hearsay.gd:178`）。
- 绘制拆成 `_draw_lines()`（原逻辑一字未改）+ `_draw_prompt()`（`scripts/hearsay.gd:400`，同 520px 上限、同底边 40px、单行高、按文字宽度收窄）。`_draw()` 现在是「有台词画台词，否则提示还挂着就画提示」。

**`scripts/main.gd`**

- `scripts/main.gd:278`：E 键分发**最优先**给旁听 ——
  ```gdscript
  if Input.is_action_just_pressed("inspect"):
      if hearsay != null and bool(hearsay.call("wants_interact")):
          hearsay.call("interact")
      elif diary != null and diary.just_closed():
          pass
      elif not _try_open_diary():
          _do_inspect()
  ```
  语义：站在说话人旁边按 E 只影响旁听，不会顺手把地上东西捡了/把日记翻开。走开/听完了 E 立刻恢复原语义。

冷却 1.5s 语义不变：只有「**听着**走出半径」才起冷却（旧语义），按 E 停下**不**起冷却（不然按 E 停了再按 E 会被自己锁 1.5s）。X1–X6 覆盖了这几种组合。

## 2. 节奏改语音驱动

**`scripts/audio.gd`**

- `func is_voice_playing() -> bool`（`scripts/audio.gd:197`）：`_voice_player == null or _voice_key == ""` → false；`_voice_deadline_ms <= 0 or now >= deadline` → false；否则 `return _voice_player.playing`。
- `play_voice()`（`scripts/audio.gd:169`）末尾 `scripts/audio.gd:180`：`_voice_deadline_ms = Time.get_ticks_msec() + int(ceil(s.get_length() * 1000.0)) + 250`；`stop_voice()`（`scripts/audio.gd:184`）清零。
  - 那个 +250ms 是**防「播放器 playing 标志最后几帧不落」**的硬期限，不是节奏本身；`playing` 一旦 false 立刻 false，所以掐断不走期限。
- `voice_ready_check()` 的每条 peaks 多回一个 `"len"`（`scripts/audio.gd:226`），V2 替身和包体核算都用它。

**`scripts/hearsay.gd`**

- `_advance_lines()`（`scripts/hearsay.gd:277`）：每帧先问 `_line_voice_active()`，`_line_t += dt`；只有「这一行逐字出完（`_line_t >= LINE_TIME=0.28`）**且**配音不响了」才 `_line_i += 1` + `_emit_line()`。
- `_line_voice_active()`（`scripts/hearsay.gd:296`）**三条兜底**（任务书 §2.2）：
  1. `_scene == ""` → false（没有配音的行退回 0.28s）；
  2. `_line_t >= VOICE_MAX(12.0)` → false（单行超过 12s 强制往下走，防死锁）；
  3. 探针无效 → false；语音被掐断 → 探针返回 false，**当帧**就往下走。
- 为什么用注入而不是直接写 `Aud`：`hearsay.gd` 要能被 `-s` 单测 `preload`，那时 autoload 还没注册，写 `Aud.is_voice_playing()` 会 `Identifier not found: Aud`。所以 `set_voice_probe(cb)`（`scripts/hearsay.gd:93`）由 `scripts/main.gd:154` 注入 `Callable(Aud, "is_voice_playing")`。
- 最后一行播完**保持显示不自动消失**（原语义不变）；此时 `_showing` 仍为 true，再按 E 才收。

## 3. 语音导入改无损

28 个 `assets/audio/voice/*.wav.import`：`compress/mode=2`（QOA 有损）→ `0`（PCM），`--import` 重导 31 步成功。

QOA 在 22.05kHz 单声道语音上最容易出的就是**金属味 / 预回声**，和用户说的「AI 嘟嘟声」高度吻合 —— 这是本次**先排除的变量**（可能不是全部原因，见 §6）。

### 包体增量

| | 字节 |
|---|---|
| 28 条源 wav | 5,547,496 |
| 改前 `.godot/imported` 28 个 `.sample`（QOA） | 1,133,716 |
| 改后 `.godot/imported` 28 个 `.sample`（PCM） | 5,557,044 |
| **增量** | **+4,423,328 B（+4.22 MiB / +4.42 MB）** |

（PCM 比源 wav 只多 9,548 B = 28 个文件头对齐，符合「mode 0 就是原样 PCM」。可播总时长 125.8s。）

## 4. 验收 V1–V5（原始输出）

### V1 · `_mdtest/hearsay_check.gd`

```
HEARSAY_CHECK_DONE fails=0 warns=0        （exit=0）
```
七条 zone 逐条：进半径 → `prompting=true showing=false`；按 E → `showing=true`；再按 E → `showing=false` 且下一帧提示回来；停播后仍站里面 → 提示重新亮；走出半径 → 全灭；`axis=TIME` → 连提示都不给。

### V2 · 逐行推进（同一次跑的原始行）

```
V2-1 events=[0, 1, 2, 3] deltas=[250, 250, 250] span=750 frames
  OK   V2 第 4 行在第 1 行之后 ≥1.5s 才出（span=750 帧）；旧 bug 是 4 行 <1s 全发完
  OK   V2 没有出现「4 个 line_started 在 1 秒内全发完」（span=750 帧 > 62）
V2-2 events=2 deltas=[751] (VOICE_MAX=12s=750 帧)
  OK   V2-2 单行配音超过 12s 被强制推进（第 2 行在第 [751] 帧）
V2-3 events=4 deltas=[18, 18, 18] (LINE_TIME=0.28s=17.5 帧)
  OK   V2-3 无配音时退回 LINE_TIME=0.28s
V2-4 events=3 deltas=[41, 18]（第 40 帧掐断）
  OK   V2-4 语音被掐断后立刻出下一行（间隔 [41, 18] 帧，不是等满 250）
```
替身 `FakeVoice.playing()` 每次被问就消耗 0.016s，4s 配音 ⇒ 250 帧 ⇒ 三个间隔 250/250/250、总跨度 750 帧（12.5s）。

### V3 · `_mdtest/audio_wire_check.gd`

```
[PASS] V3 28 条语音导入格式全为 16bit PCM：count=28 non_pcm=[]
V3 len_min=2.614s len_max=6.825s len_total=125.8s
[PASS] V3 最长一条 a2_well_1: format=1 mix=22050Hz stereo=false data=300978B 期望≈300978B 比值=1.000
WIRE voice stream formats=[1] (1=16bit PCM, 3=QOA)
AUDIO_WIRE_CHECK_DONE fails=0 warns=0
```
最后那条 `data.size() == 帧数×2` 是**反作弊**：只改 `.import` 不重导时 `fmt` 可能已经是 1 而 `data` 还是 QOA 的几十分之一，比值会掉到 0.03。

### V4 · 回归（全部 0 挂）

```
greybox_check   solids=238/299/379/649/834  hotspots=10/11/13/12/8
                standable=15101  to_a5=13613  blocked_at_step=[145,155,793,395]
                REACH_OK=true  UNEXPLAINED_BLOCKS=0  → 与任务书逐位一致
camera_band_check   RESULT checks=32 FAILS=0
hud_layout_check    HUD_CHECK_DONE fails=0
scene_bake_check    SCENE_BAKE_CHECK_DONE fails=0 checks=3048
phasing_check       PHASING_CHECK_DONE fails=0 warns=0
npc_check           NPC_CHECK_DONE fails=0
sort_check          SORT_CHECK_DONE fails=0
asset_draw_check    ASSET_DRAW_CHECK_DONE fails=0
audio_check         AUDIO_CHECK_DONE fails=0（13 个 WAV / 22050Hz·16bit·单声道 / 5 条循环接缝 0.02）
audio_wire_check    AUDIO_WIRE_CHECK_DONE fails=0 warns=0
hearsay_check       HEARSAY_CHECK_DONE fails=0 warns=0
```

### V5 · 实机截图（**去掉** `--headless`，真窗口 + 真音频）

```
SHOT1 zone=a1_1926/坡上 at=(464.0, 256.0) prompting=true showing=false voice=false
SHOT res://lab/hearsay/1_zone_prompt.png (1280x720)
SHOT2 after_E pressed=true showing=true voice=true line_i=0
SHOT3 voice_playing_for=4.24s frames=1019 line_i_after=1 line_t=0.31
SHOT res://lab/hearsay/2_line_two.png (1280x720)
SHOT4 line2 voice=true prompting=false showing=true        （exit=0）
```

- `lab/hearsay/1_zone_prompt.png`：屏幕底部只有一条窄提示条 `〔有人在说话〕按 E 听`，没有任何台词。
- `lab/hearsay/2_line_two.png`：同一位置按 E 之后，字幕框里是 `甲：沈家赔了三十块洋钿。` / `乙：三十块？不少了。` 两行（第 2 行已逐字出完）。
- `voice_playing_for=4.24s` 是**真实** AudioStream 播完的时长（任务书里说的「4.2 秒」对上了），也就是旧版 4 句全发完的时间窗。

截图脚本：`lab/_h2_shot.gd`（**未提交**，见 §8）。两个坑记一下：
1. `Input.action_press()` 记的「按下帧」是调用时的 process frame，而 `main.gd` 用 `is_action_just_pressed()` 比这一帧 ⇒ 必须在**帧首**按（从 `await RenderingServer.frame_post_draw` 回来直接按会晚一帧、just_pressed 永远落空，表现是「按 E 没反应」）。
2. 这台机不锁帧（~240fps），等语音的循环不能按帧数限时（900 帧只走了 3.7s）；要按挂钟限时。

## 5. 改了哪些旧断言、为什么

任务书允许按新语义改 `_mdtest/hearsay_check.gd`，实际改动 4 处 + 新增 1 组：

| 位置 | 旧断言 | 新断言 | 为什么 |
|---|---|---|---|
| `_h4()`（`_mdtest/hearsay_check.gd:191`） | 进半径就 `is_showing()==true` | 进半径 `prompting=true / showing=false`；按 E 后 `showing=true`；再按 E 后 `showing=false` 且提示回来；走出半径全灭 | 旧语义正是用户报的 bug（「没按就开始说」），必须翻面 |
| `_h5()`（`:233`） | 时间轴下 `not is_showing()` | 同上 + `not is_prompting()` | 时间轴里连提示都不该有（提示只属于空间轴） |
| `_h6()`（`:258`） | 进半径后空转 60 帧看归档 | 先进半径、`interact()`、再空转 300 帧 | 不按 E 不会开腔，60 帧也不够 4 行（改成 0.28s 兜底下 300 帧更稳） |
| `_x_cooldown()`（`:331`）X1–X6 | 「进半径自动响」 | X1 只提示→按 E 才 fired=1；X2 出半径 false；X3 冷却内 `interact()` 返回 false；X4 站够冷却仍不自动响；X5 边听边走才计冷却→冷却中走回不提示→100 帧后只提示→按 E 重播；X6 切轴立刻闭麦 | 冷却必须挂在「真的在听」上，否则按 E 会把自己锁住 |
| 新增 `_v2_voice_paced()`（`:409`） | — | 4 条 V2 断言 | 任务书 §3 V2 |

`_mdtest/audio_wire_check.gd` 同步改 4 处 + 新增 V3：
- A1-5（`:201`）加 `idle_before_E == 0`（进半径 60 帧内不许发声）与 `interact()`；
- A1-6（`:229`）/A1-7（`:259`）先 `update` 一帧让提示亮 → `interact()` → 再验「第 2 行时走出半径 / 切时间轴 ⇒ `stop_voice` 一次且不再 emit」；
- 新增 `_chk_v3()`（`:329`）= V3。

## 6. 还有哪些「不对劲」但这次没动

**先说明：本机没有视觉/听觉模型，下面全是数值体检（`lab/_h2_voice_metrics.py` → `lab/_h2_voice_metrics.txt`），不是人耳复核。**

体检结论：**没有发现「提示音」那种单音**（28 条里没有任何一条存在比邻域中位数高 **20×** 的窄峰，50/60Hz 工频最大只有 15×/13× 中位数，属正常齿音范围）。所以「嘟嘟声」不是"文件里塞了个 beep"，更像三件事叠加——前两件这次已经改掉，第三件得重新生成：

1. **【已修】四声齐发**（节奏）—— 这是"嘟嘟/嗡嗡"最可能的物理来源：4 条 22.05kHz 语音在 1.1s 内互相打断、叠在一起，听感就是持续的"呜——"。
2. **【已修】QOA 有损**（导入）—— 预回声/金属味。
3. **【没动】两条源文件本身数字削波**：
   - `a4_site_1.wav`：`peak=1.000`，**7 个采样顶到满刻度**；
   - `a5_road_0.wav`：`peak=1.000`，**4 个采样削波**，相邻样本跳变 369 次（28 条里最多）。
   - 削波是**生成时就烘进文件**的，A1 的 0.85 归一化只是在播放时整体缩，缩不回波形。这两条要么重新生成，要么单独降 3~6dB 减小失真（会比其他句子明显小声，A1-2 的「峰值差 ≤3dB」会红）。**建议重新生成这两条**，正好也在用户"音频都要重新生成"的范围里。
4. **【没动】3 条首部静音太长**，配合新节奏会变成「按 E 之后先干等」：
   - `a4_site_1` **0.93s**、`a2_field_0` 0.50s、`a4_field_3` 0.26s。
   - 这直接让 a4_site 那一场「按 E 后快 1 秒没声音但字幕已经在」。可以在 `play_voice` 里动态裁首部静音（要现造 `AudioStreamWAV.data`，本次没做，怕引入新变量）。
5. **【没动】字幕框高度按整段 4 行预留**，只出到第 2 行时下半块是空的（V5 截图②看得到）。这是 H1 的原始设计（避免逐行跳高），不算 bug，但用户如果觉得"框里有空"，可以改成跟着 `_line_i` 长高。
6. **【没动】旁的听感问题（不属于本次白名单）**：`scripts/world_view.gd` / NPC 那条线正在被另一个子代理改，本次一行没碰。

## 7. 复现

```bat
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/hearsay_check.gd > lab\_out_h.txt 2>&1"
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/audio_wire_check.gd > lab\_out_aw.txt 2>&1"
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/greybox_check.gd > lab\_out_greybox_check.txt 2>&1"
rem V5（真窗口，会弹窗）：
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --path . -s res://lab/_h2_shot.gd > lab\_out_shot.txt 2>&1"
```

`Failed to open user://logs` / `Failed to read the root certificate store` / 退出时 RID·ObjectDB leaked 是沙箱噪声。

## 8. 提交范围 / 未跟踪的临时件

本次提交（本地一次 commit，不 push）：
`scripts/hearsay.gd`、`scripts/audio.gd`、`scripts/main.gd`、`_mdtest/hearsay_check.gd`、`_mdtest/audio_wire_check.gd`、`assets/audio/voice/*.wav.import`（28 个）、本文件。

**故意没提交**（草稿区，和 `lab/` 下其它几百个 `_*.py/_*.txt` 一样不入库）：
- `lab/_h2_shot.gd` —— V5 截图器（去掉 `--headless` 才跑得动，纯手工验收工具）；
- `lab/hearsay/1_zone_prompt.png`、`lab/hearsay/2_line_two.png` —— V5 两张截图；
- `lab/_h2_voice_metrics.py` / `lab/_h2_voice_metrics.txt` —— §6 的体检脚本与明细。

`data/frames.json`（台词一字未改）、`scripts/world_view.gd`、`assets/npc/**`、`美术资产/**`、`project.godot` 全程未碰。