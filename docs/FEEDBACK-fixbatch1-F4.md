# FEEDBACK · fixbatch1 · F4 配音句间停顿

> 执行：f4-pause，2026-11-27。基线 `bacf7f3`（任务书）/ 父提交 `9170088`。
> 白名单内只改三个文件：`scripts/hearsay.gd`、`_mdtest/hearsay_check.gd`、本文件。
> `git status` 里 `project.godot` / `README.md` / `_ref/**` / `_mdtest/assets/**` 的改动是别的线（F1/F3 等）的 WIP，**本线一个都没碰**。

## 1. 结论先说

「一句话说完、打句号的地方没有停顿」是**节奏层的逻辑问题**，不是需要重做 TTS 的素材缺陷：
配音素材句尾本来就只有 **1–28 ms** 的静音（见 §3 实测），而 `WAIT(i)` 在旧实现里**只有状态、没有时间**——
语音一结束（探针返回 false 的那一帧）就停在 WAIT 等按键。听的人若连着按空格/左键，
四句就一帧不差地接上了，听感就是「连成一串」。

修法：给 WAIT 加一个计时器 `_wait_t`，非最后一行停满 `LINE_GAP` 秒后**自动**进下一行；
手动 `advance()` 走同步分支，不受计时器影响。最后一行维持旧行为（停在 WAIT 等按键，不自动关）。

## 2. 改了什么

### `scripts/hearsay.gd`

| 位置 | 内容 |
| --- | --- |
| `scripts/hearsay.gd:57-62` | 新增 `const LINE_GAP := 0.35`，注释写清它是「一句语音播完、字也出完之后，停多久再进下一行」，并给了可调区间（<0.2 仍连串，>0.8 拖沓） |
| `scripts/hearsay.gd:98` | 新增 `var _wait_t := 0.0`（WAIT 已停秒数） |
| `scripts/hearsay.gd:406-415` | 新增 `_tick_wait(dt)`：`_line_i + 1 >= _lines.size()` 时**直接早退**（= 最后一行不自动收）；否则累加 `_wait_t`，`>= LINE_GAP` 调 `_next_line()` |
| `scripts/hearsay.gd:418-428` | 新增 `_next_line()`：`advance()` 与 `_tick_wait()` 共用的唯一「进下一行」入口，两路语义一致 |
| `scripts/hearsay.gd:187-209` | `advance()`：WAIT 分支改调 `_next_line()`（同步、当帧生效）；LINE 分支进 WAIT 时清零 `_wait_t` |
| `scripts/hearsay.gd:388-403` | `_advance_lines()`：进入 WAIT 的当帧把 `_wait_t` 清零；WAIT 态转发给 `_tick_wait()` |
| `scripts/hearsay.gd:298 / 334 / 350` | `_start()` / `_hard_reset()` / `_soft_close()` 清零 `_wait_t`（换 zone、走出半径、切轴、世界停都不该带着上一句的剩余停顿） |
| `scripts/hearsay.gd:16-24` | 文件头状态机注释同步成 F4 语义 |

### `_mdtest/hearsay_check.gd`（+113 行，只新增，未改任何既有断言）

- `_v1()`（V1）：假 tl + 按帧假配音（`FakeVoice.arm(2.0)`）自动跑到第 4 行，记录每行 `line_started`
  与「语音播完进 WAIT」的帧号，逐对断言
  `相邻 line_started 帧差 × 0.016 ≥ 上一行语音实测时长 + LINE_GAP`，
  并断言「最后一行停在 WAIT、没有自动关」。
- `_v2()`（V2）：WAIT 中直接 `advance()`，断言同一调用内进入下一行、`line_started` 同步 +1、帧差 0（< 1 帧）；
  再跑一条**不按键**的对照，断言 WAIT 自己停满 `LINE_GAP` 才走。

## 3. LINE_GAP 为什么取 0.35 秒

- 素材实测（见下）句尾静音只有 1–28 ms ⇒ 0.35 s 之后，两句之间的实际留白 ≈ **0.36 s**。
  汉语日常对话的换气 / 句号停顿大致在 0.2–0.5 s，0.36 s 落在「听得出来是句号」但「不拖」的区间正中。
- 下限约束：< 0.2 s 在 22 kHz 下听感仍偏「连读」；上限约束：> 0.8 s 会让人觉得播放卡住
  （这四句总时长本来只有 1–4 s）。
- 它是**纯逻辑常量**，改一个数字就能调，不需要重做任何音频。

## 4. 门禁数字（本机实跑）

### V1 · `lab/_out_h4.txt`（`hearsay_check`，headless）

```
line 0->1: delta=2.352s voice=2.000s gap=0.352s (frames 147/125/22)
line 1->2: delta=2.352s voice=2.000s gap=0.352s (frames 147/125/22)
line 2->3: delta=2.352s voice=2.000s gap=0.352s (frames 147/125/22)
starts=4 voice_ends=4 state=WAIT i=3 open=true
PASS every delta >= previous voice + LINE_GAP (bad=0)
PASS last line stays in WAIT, not auto-closed
```

帧长 0.016 s（假 tl 不挂树，`_dt()` 固定 0.016），所以：
语音 125 帧 = 2.000 s，停顿 22 帧 = 0.352 s ≥ `LINE_GAP=0.35`，
相邻两行差 147 帧 = 2.352 s = 2.000 + 0.352。

### V2 · 同一次运行

```
wait_t=0.000s before_i=0 -> state=LINE i=1 line_started 1->2 frames=0
PASS advance() in WAIT -> next line in the same call
PASS advanced before the pause elapsed (wait_t=0.000 < 0.35)
no-input auto advance after 0.352s (22 frames)
PASS WAIT holds ~LINE_GAP without input (0.352s)
```

手动推进帧差 **0 帧**（< 1 帧）。

### 汇总

- `HEARSAY_CHECK_DONE fails=0 warns=0`
- 六套回归：`npc_check fails=0`、`sort_check fails=0`、`asset_draw_check fails=0`、
  `phasing_check fails=0 warns=0`、`scene_bake_check fails=0 checks=3048`、`greybox_check exit=0`
- greybox 基线逐位不变：
  `solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、`standable=15101`、
  `to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`band_total=288`、
  `UNEXPLAINED_BLOCKS=0`、`REACH_OK=true`
- H9 读的是本轮**新跑出来**的 `lab/_h3_*.txt`（已用本轮输出覆盖），不是旧文件。

## 5. 「句号处没停顿」：素材问题还是逻辑问题（判断依据）

取证实跑 `lab/_f4_voice_tail.py`（10 ms 窗口，-34 dBFS 阈值，读 `assets/audio/voice/*.wav` 28 条）：

```
file                 dur    head_s  tail_s
a1_bang_0.wav          1.88   0.000   0.005
a1_bang_1.wav          1.13   0.010   0.019
a2_field_3.wav         4.55   0.010   0.013
a3_field_1.wav         1.71   0.010   0.028
...
COUNT=28
TAIL min=0.001 max=0.028 mean=0.011
```

- 28 条全部：句尾静音 **1–28 ms（均值 11 ms）**，句首静音 0–10 ms。
  ⇒ 两条语音直接相接时，素材自带的间隙只有 **11–29 ms**，人耳听不出来，就是「连成一串」。
- 这不是 TTS「漏生成了停顿」，而是 `lab/_voice_post.py:36-45` 的 ffmpeg 滤镜
  `silenceremove=start_threshold=-45dB:start_silence=0.02`（正反各一次）主动把首尾静音裁掉了——
  它自己的第 3 条设计目标就是「掐掉首尾静音，按下 E 后别干等」。
- 所以：**素材是「按设计不带句间留白」，不是「素材坏了」**；缺的停顿本来该由播放节奏层补，
  旧 `hearsay.gd` 的 WAIT 没有时间维度，就漏掉了。⇒ 判定为**逻辑问题**，不需要重跑 TTS。

### 若将来想改成「素材自带停顿」（不推荐，仅列方案）

- **方案 A（本次采用，推荐）**：逻辑层 `LINE_GAP`，一处可调、素材零改动、与 TTS 无关。
- **方案 B（做进素材）**：在 `lab/_voice_post.py` 的滤镜链**末尾**（`areverse + afade` 之后）
  追加 `apad=pad_dur=0.35`，再 `python lab/_voice_post.py --write` 覆盖 `assets/audio/voice/`，
  并按任务书铁律 4 跑一次 `--headless --path . --import` 重导。
  代价：①每条 wav 多 0.35 s 尾静音，与逻辑层 `LINE_GAP` 会**叠加**（选 B 就要把 `LINE_GAP` 设 0）；
  ②要重跑一条既有后处理链（本任务书禁止我执行，故未做）。
- **方案 C（TTS 提示词层面）**：在文本里塞标点/停顿标记让模型自己生成停顿 —— 要重跑 TTS，未执行，
  且 qwen TTS 对长标点不保证生效。

## 6. 做不到 / 需要 lead 定的

- **不许动 `scripts/main.gd`、`scripts/audio.gd`**：本次不需要它们配合（按键入口仍是 `main.gd` 原有的
  `hearsay.advance()`，语音信号 `line_started` / `voice_stopped` 语义没变），所以没有阻塞项。
- WAIT 自动推进前那 0.35 s 里，右下角「▽ 空格 / 点击」提示会闪一下（`_draw_lines` 只在 WAIT 画它）。
  要消掉只需在本文件里把提示限制成「最后一行才画」，属本文件白名单内，但会改既有截图观感，
  没有本次授权的验收口径，留 lead 决定。
- `voice_stopped` 在「自然播完 → 自动进下一行」时不会多发（`_voice_on` 仍为 true，行为与旧版一致）；
  只有 `advance()` 跳过本行 / 收场时才会发，H3/H7/H8 的既有断言全绿可证。
- 取证/跑测脚本 `lab/_f4_voice_tail.py`、`lab/_f4_run.cmd`、`lab/_out_h4.txt` 留在工作区**未提交**
  （`lab/` 本来就不跟踪）。