# A1 · 音频接线执行文档（音效 8 个 + 语音 28 条）

> lead 签发 2026-11-27 15:40 · 对应 `docs/剩余工作流程表.md` 的 **A1**
> 前置：M1 地图 ✔ / N2 NPC ✔ / H1 旁听 ✔ 均已验收
> 预估 3h　执行会话：一个　写者锁：`scripts/main.gd`（现在空着）、`scripts/audio.gd`、`scripts/hearsay.gd`

---

## 0. 一句话

`scripts/audio.gd` 里那 13 条 WAV **从来没有人调用过**（文件头注释自己写着「本文件不接线」），`assets/audio/voice/` 里的 28 条配音**一次都没播过**。这一步就是把它们接上：

1. 给 `audio.gd` 加语音能力（它现在只有 `play()` 音效和 `ambient()` 底噪，**没有 play_voice**）；
2. 把 8 个音效 key 接进真正的动作点；
3. 让旁听字幕（`scripts/hearsay.gd`）每出一行，就响对应那一句配音。

**不是重做音频资产**。WAV 全部已经生成好、`.import` 齐全，你只写调用。

---

## 1. 现状（我查过了，别重复查）

| 项 | 现状 |
|---|---|
| `scripts/audio.gd` | autoload 名 **`Aud`**（不是 Audio）。已有 `play(sfx)` / `ambient(frame_id)` / `stop_ambient()` / `set_volume_db(bus,db)` / `ready_check()`。**没有语音** |
| 音效 | `assets/audio/*.wav` 共 8 条，key 见 `SFX_PATHS`（L20-29） |
| 底噪 | `assets/audio/amb_*.wav` 共 5 条，按帧 id 循环，**已经在接**（`ambient()` 有人调） |
| 语音 | `assets/audio/voice/` 共 **28** 条，命名 `<场景>_<行号>.wav`，7 场景 × 4 行 |
| 旁听字幕 | `scripts/hearsay.gd` 已验收，7 条 zone，每条 4 行，**和语音是一对一的同一个对话** |

**语音文件名就是场景 id，一共这 7 个**：

```
a1_bang  a2_well  a2_field  a3_field  a4_site  a4_field  a5_road
```

---

## 2. 三件事，按顺序做

### 2.1 给 `scripts/audio.gd` 加语音

**新增，不许改已有的 `play()` / `ambient()` 签名**（底噪在跑，改了会连带崩）：

```gdscript
const BUS_VOICE := "Voice"
const VOICE_ROOT := "res://assets/audio/voice/"
const VOICE_SCENES := ["a1_bang","a2_well","a2_field","a3_field","a4_site","a4_field","a5_road"]
const VOICE_LINES := 4          # 每个场景固定 4 行
const VOICE_DB := 0.0
const VOICE_TARGET_PEAK := 0.85 # 归一化目标（理由见下）

func play_voice(scene: String, line: int) -> void
func stop_voice() -> void
func voice_ready_check() -> Dictionary   # 返回 {"loaded": 28, "missing": [], "peaks": {...}}
```

**必须做音量归一化，这不是可选项。** 28 条配音的峰值实测是 0.178–1.000，差 15dB——不归一化的话，同一场对话里第一句响得吓人、第四句像蚊子叫。

做法：**加载时算峰值，折算成增益，播的时候乘上去**（不改 WAV 文件、不动 `.import`）：

```gdscript
var peak := 0.0
for s in stream.data:            # AudioStreamWAV 的 16bit PCM
    ... 取绝对值最大值 / 32768.0
var gain := VOICE_TARGET_PEAK / maxf(peak, 0.001)
```

播的时候 `player.volume_db = VOICE_DB + linear_to_db(gain)`。

> 别用 AudioEffectCompressor 压：那是动态处理，会把人声的「远近感」压平，而且 Web 导出下行为不稳。算峰值是确定性的。

**语音走自己的 bus（`Voice`）**，不要塞进 SFX 那 8 个 player 池——语音会很长（一句可能 3~5 秒），占了池子会把脚步音挤掉。

### 2.2 音效接到真实动作点

8 个 key，每个至少要有一个**真的会走到**的调用点。下面是我给的落点，实际代码结构不一样就按实际走，但**不许为了凑调用点去改别的逻辑**：

| key | 什么时候响 | 落点 |
|---|---|---|
| `step_1` / `step_2` | 走一步（两个音交替，避免机械感） | `scripts/main.gd:271` 附近，`player.walk_phase` **跨过 0.5 边界**时（不是每帧） |
| `axis` | SHIFT 切轴 | `scripts/main.gd:245` `tl.toggle_axis()` 之后 |
| `shift_fwd` / `shift_back` | 时间轴推帧 | `scripts/timeline.gd` 里帧号 +1 / −1 的分支，**同一个函数内** |
| `collect` | 收进一条证据 | `EvidenceStore` 写入成功的那一处（不是打开档案时） |
| `ui_toggle` | 开/关档案、书本、归档表 | `archive.toggle()`（L219）、`ending_form.toggle()`（L227）、`_try_open_diary()` 成功处，各一次 |
| `ending` | 结局收束开始 | `scripts/ending_outro.gd` 的 `play()` 第一行 |

**三条铁律**：

1. **脚步音按「跨过半格」触发，不按时间触发**。按住方向键连发时 `STEP_INTERVAL=0.13`，13 帧能走 4 步，按帧触发会响 13 次。
2. **同一个 key 不要在两个地方都调**，重叠播放会加倍音量（池子是可重叠的，这是特性不是 bug）。
3. **开着的 UI 不放音效**。`main.gd:235` 那条 `return` 之后世界是停的，音效点要放在它**前面**能覆盖到的位置，或者干脆只放在打开/关闭那一下。

### 2.3 旁听字幕逐行配音（核心）

`scripts/hearsay.gd` 每开始显示一行，就播这一句的配音：

- 给 `hearsay.gd` 加一个 **signal**（例：`signal line_started(scene: String, line: int)`），在「开始出第 i 行」那个分支里 emit；
- `scripts/main.gd:177` 你上一笔加的那处 `hearsay.update(tl)` 旁边，把 signal 连到 `Aud.play_voice`；
- 走出半径 / SHIFT 切轴 / 世界停 —— 这三种收场必须 `Aud.stop_voice()`，和 `hearsay.hide_now()` 同一处。

**字幕和配音要对上，必须先给 zone 补场景 id。** `data/frames.json` 里每条 `hearsay` 现在只有 `who`（显示名，比如「老井边」），**没有场景 id**，而语音文件名用的是场景 id。所以：

> 给 7 条 zone 各加一个 `"scene"` 键。**只加这一个键，别的什么都不许动。**

| 帧 | zone 的 `who` | 新增 `"scene"` |
|---|---|---|
| a1_1926 | 坝上 | `a1_bang` |
| a2_1951 | 老井边 | `a2_well` |
| a2_1951 | 田边 | `a2_field` |
| a3_1976 | 田边 | `a3_field` |
| a4_2001 | 超市工地外 | `a4_site` |
| a4_2001 | 田边 | `a4_field` |
| a5_2026 | 路口 | `a5_road` |

改完 `git diff --numstat data/frames.json` 应该是 **7 加 0 删**（一行一条 zone，如果 json 是单行格式就不是这个数，按实际报）。

---

## 3. 门禁（我会逐条自己复跑，不看你的自述）

新建 `_mdtest/audio_wire_check.gd`，headless 可跑，输出 `AUDIO_WIRE_CHECK_DONE fails=N warns=N`：

- **A1-1** `Aud.voice_ready_check()["loaded"] == 28`，`missing` 为空数组
- **A1-2** 28 条峰值归一化后，最响和最轻的差 **≤ 3dB**（改前是 15dB，这条是这条线的主要产出）
- **A1-3** 8 个 SFX key 全部 `_sfx.has(k) == true`
- **A1-4** 7 条 zone 的 `scene` 键全部存在，且**恰好是那 7 个合法值**（多一个少一个都算挂）
- **A1-5** 模拟：进 zone 半径 → 出 4 行 → `line_started` 依次 emit `(scene,0..3)`，**顺序和次数都对**
- **A1-6** 模拟：出到第 2 行时走出半径 → `stop_voice()` 被调用一次，且**不再继续 emit**
- **A1-7** 切时间轴（`axis=TIME`）→ `stop_voice()` 一次，之后不 emit
- **A1-8** 每个 SFX key 在 `scripts/*.gd` 里的 `Aud.play("<key>")` 文本出现次数 **≥ 1**（源码扫描，防「写了但没接」）

> A1-5/6/7 的写法：把 `Aud` 换成一个记录用的替身（duck typing：只记 `play_voice/stop_voice/play` 调用），`hearsay` 照常跑。**不要真的去听**，headless 没有声卡，`AudioStreamPlayer.playing` 在 headless 下不可靠。

---

## 4. 回归基线（一位都不许变）

```
greybox   solids=238/299/379/649/834  hotspots=10/11/13/12/8
          standable=15101  to_a5=13613  blocked_at_step=[145,155,793,395]
          REACH_OK=true  UNEXPLAINED_BLOCKS=0
scene_bake  SCENE_BAKE_CHECK_DONE fails=0 checks=3046
phasing     PHASING_CHECK_DONE fails=0 warns=0
sort        SORT_CHECK_DONE fails=0
npc         NPC_CHECK_DONE fails=0
hearsay     HEARSAY_CHECK_DONE fails=0 warns=0
```

`data/frames.json` 的改动只允许是那 7 个 `scene` 键——**`shapes` / `hotspots` / 已有的 `hearsay` 字段一个字节都不许动**。改完自己比一次（`git diff` 逐行看，或者照 `lab/_hear_apply.py` 那种「写回后 json 往返字节一致」的写法先验证）。

---

## 5. 运行环境（这台机器的坑）

```powershell
$g = "D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
cmd /c "`"$g`" --headless --path . -s res://_mdtest/audio_wire_check.gd > lab\_out_audio.txt 2>&1"
Get-Content lab\_out_audio.txt | Select-String 'DONE|FAIL'
```

- `& $g ...` 和 `Start-Process -RedirectStandardOutput` 都报 `Access is denied`，别试。
- 控制台是 **GBK**，只 grep 英文。
- `ERROR: Failed to open 'user://logs/...'`、`Failed to read the root certificate store` 是沙箱噪声。

---

## 6. 交付

1. 本地 commit（**不 push**），message 用 `feat(audio): ...`，正文写清 8 个音效各自的落点函数名和行号、语音归一化的实测峰谷差。
2. `docs/FEEDBACK-audio-wire-exec.md`：A1-1..A1-8 每条**照抄实际输出行**、8 个音效落点表（key → 文件:行 → 触发条件的文字描述）、改前改后峰值对照表、六套回归对照。
3. 回报：commit hash、A1-1..A1-8 有无未过、以及你有没有「不敢擅自决定」的地方。

---

## 7. 明确**不做**的事

- 不做音乐（X1 已后置，赛前不动）
- 不做音量设置界面（`set_volume_db` 已经有，但界面上赛前不接）
- 不做年代混响（这是加分项，A1 做完有余量再说；真要做是给 Voice bus 挂 `AudioEffectReverb`，按 `tl.current().year` 调 room_size，**但 Web 导出下 AudioEffect 有兼容风险，先别碰**）
- 不重新生成任何 WAV，不动 `.import`
- 不为了好听去改 WAV 的采样率/位深

---

## 8. 需要你展现判断力的地方

- `timeline.gd` 里推帧可能不止一个入口（键盘、滚轮、UI 按钮），**按实际的入口数接线**，不要只挂一个导致「只有键盘有声」。
- 如果 `player.walk_phase` 的语义和我猜的不一样（我按「0..1 循环的走路相位」理解），**照实际改**，并在反馈里写清你用什么判「走了一步」。判据必须是「位置真的变了」，不能是「按着键」。
- 如果 `Aud` 在 headless 下 `_ready()` 会因为没有声卡报错，**先修到能跑**（这是真 bug，不是噪声），别用 try 吞掉。