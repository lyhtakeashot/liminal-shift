# 任务书 H1：旁听（走近就听见，按键不做）

> 立项 2026-11-26，lead 签发　**改版 2026-11-27 15:05（v2）**
> v2 改了四处：①H7 基线数字过期（a4/a5 是 649/834，不是 812/897）；②§9 的运行姿势换了（`& godot` 现在报 Access is denied）；③**七条 zone 的圆心全部改到「该场景 NPC 对的中点」**（v1 的坐标来自旧地图，跟 `data/npc.json` 差 10–20 格，会重现「声音在响、四周没人」）；④新增 H9 守门员，NPC 一挪 zone 不跟着挪就红。
> 比赛截止：北京时间 2026-12-02 05:37。

---

## §0 一句话目标

玩家走到村里的某个地方，**自动听见**两个人在说话（字幕，3–4 行，逐字出）。
主角不开口、不用按键、**听完不进行李档表**。7 条，散布在五帧。

## §1 为什么是这个形态（别自己改）

- `docs/npc.md` §2.1 写着「主角不说话，只是听见」⇒ **不做按键交互**，靠近就听。
- §2.1 还写着「旁听内容**永远不进归档表**」⇒ **绝对不能复用 `EvidenceArchive` 的卡片**，必须是一条独立字幕。这也是为什么它不能走 `hotspots`（现有 hotspot 带 `text` 的都会进归档表）。
- §2.1 又写「只在空间轴可听；时间轴听不见」⇒ `tl.axis != SPACE` 时必须压掉。
- §2.3「人嘴给方向，物证给结论」⇒ 旁听台词**不许**给出可填进归档表的事实。

## §2 台词已经写好了，逐字抄，一个字不许改

权威版本：**`docs/npc.md:265-348`**（§5.5）。你的活是**搬运 + 呈现**，不是写台词。抄错一个字就是改剧情。

台词是为「五帧读下来 = 赔偿→天灾→遗忘→迷信→邪门」这个反差设计的，两条激情案是「几号、谁先动手、判几年，人人记得」的标尺。**别合并、别删行、别润色。**

## §3 数据：`data/frames.json` 每帧加一个**新的**顶层键

**只加 `"hearsay"` 键，`shapes` 与 `hotspots` 一个字节都不许动。**

这是本线最大的安全阀：不碰 `shapes`/`hotspots` ⇒ `greybox_check` 的 `solids`（**238/299/379/649/834**）与 `hotspots`（10/11/13/12/8）**必须一位不变**。

结构（照抄，`at` 是圆心世界坐标）：

```json
"hearsay": [
  {"who": "坝上", "at": [464, 256], "radius": 72,
   "lines": ["甲：沈家赔了三十块洋钿。", "乙：三十块？不少了。",
             "甲：仁至义尽。陆家也认了。", "乙：认了就好。这年头，肯赔钱的主儿不多。"]}
]
```

### 七条的位置（**圆心 = 该场景两个 NPC 的中点**，不是我手拍的）

| # | 帧 | who | zone `at` | r | 依据 |
|---|---|---|---|---|---|
| 1 | `a1_1926` | 坝上 | `[464, 256]` | 72 | `w1 (512,256)` + `w2 (416,256)` 的中点 |
| 2 | `a2_1951` | 老井边 | `[2048, 832]` | 72 | `w1 (2048,768)` + `w2 (2048,896)` 的中点 |
| 3 | `a2_1951` | 田边 | `[4032, 512]` | 72 | `m1 (4032,448)` + `m2 (4032,576)` 的中点 |
| 4 | `a3_1976` | 田边 | `[4032, 512]` | 72 | `w1 (4032,448)` + `w2 (4032,576)` 的中点 |
| 5 | `a4_2001` | 超市工地外 | `[2816, 1184]` | 72 | `m1 (2816,1120)` + `m2 (2816,1248)` 的中点 |
| 6 | `a4_2001` | 田边 | `[4040, 512]` | 72 | **例外：这一条现场没有 NPC**（见下） |
| 7 | `a5_2026` | 路口 | `[2048, 1664]` | 96 | `w3 (2048,1600)` + `m3 (2048,1728)` 的中点（= 老槐） |

（A1 一条、A2 两条、A3 一条、A4 两条、A5 一条 = 7 条。`radius` 用 96 的只有 a5，因为环岛路面宽。）

> **第 6 条是唯一的例外，别试图"修"它**：2001 年这两场戏（超市工地外 / 田边）说话的是**同一对** M1/M2，而一帧只能摆一对人。把他们放超市，田边那条就没人在场。放田边，超市那条就没人。既然一帧是快照，只能二选一——我选超市（迷信化是这条线的主 beat）。这条字幕照常触发，只是**玩家看不到说话的人**。等以后真有余量再决定挪不挪，现在不要改 `data/npc.json`（那是另一条线的文件，你只读）。

## §4 呈现：`scripts/hearsay.gd`（新建）

- 底部居中字幕块，宽约 520px，最多 4 行，每行 ≤ 24 字。
- **逐字出**（参考 `scripts/diary_view.gd` 的逐字做法，别自己发明一套），每行约 0.28s 出完；一行出完再出下一行。全部出完后**保持显示**（不自动消失）。
- `甲：` / `乙：` 前缀用两种颜色区分（甲方用 HUD 现有的正文色，乙方用略暗一档）。
- 走出半径 → 0.25s 淡出。
- 冷却 1.5s：走出再走进才重播；站在里面不会循环重播。
- 字体沿用 `scripts/hud.gd` 取字体的方式，**不许 new 一个 FontFile**。
- **圆心的地形可能是实心道具**（井台、槐树、坝）：玩家站不到圆心也要能触发，所以判定用「玩家与圆心的距离 ≤ r」，**不要**要求圆心可达。H4 直接把玩家瞬移到圆心是测试手段，不代表玩家真能站那儿。
- 接口（照签）：

```gdscript
extends Control
func update(tl) -> void        # 每帧调一次；内部读 tl.char_pos / tl.axis / tl.current()
func is_showing() -> bool
func hide_now() -> void
```

`update()` 里自己判：`tl.axis != Timeline.Axis.SPACE` → 立刻隐藏并 return。

## §5 `scripts/main.gd` 的改动

`main.gd` **现在是干净的**（2026-11-27 15:05 实测 `git status --short scripts/main.gd` 无输出，HEAD 上没有未落地的 ending 改动）。开工前再核一次：

```powershell
git status --short scripts/main.gd ; git log --oneline -3
```

- 若 `git status` 有输出 ⇒ **停下问 lead**。
- 干净则只许加这 4 处（**用 `grep -n` 定位符号，别按行号硬改**——文件在长）：
  1. preload 区（挨着 `const DiaryView = preload(...)`）：`const Hearsay = preload("res://scripts/hearsay.gd")`
  2. 状态区（挨着 `var outro: Control = null`）：`var hearsay: Control = null`
  3. `_make_outro()` 函数体内追加 `hearsay = Hearsay.new()` + `hearsay.name = "Hearsay"` + `add_child(hearsay)`
  4. `_process(delta)` **最前面**：`if hearsay != null: hearsay.update(tl)`
- **不要**把旁听加进「世界停」那个 early-return——旁听不打断行走，你是边走边听见的。
- `_process` 里 `tl` 的变量名若与上面不符，按实际改名，别新造一个。

## §6 验收表

| 编号 | 断言 | 怎么验 |
|---|---|---|
| **H1** | 7 条全部就位：A1×1 / A2×2 / A3×1 / A4×2 / A5×1，每帧 `hearsay` 是数组 | `_mdtest/hearsay_check.gd` |
| **H2** | 每条 `lines.size()` 在 3–4 之间、每行 ≤ 24 字 | 同上 |
| **H3** | **逐字锚点**：每条的**首行**与 `docs/npc.md:265-348` 完全一致（把 7 个首行写成 `const` 锚点，字符串相等，不是肉眼） | 同上 |
| **H4** | 走近触发：把玩家瞬移到 zone 圆心 → `is_showing() == true`；每条都验 | 同上 |
| **H5** | 时间轴不触发：`tl.axis = TIME` 时 `is_showing() == false`（5 帧都验） | 同上 |
| **H6** | 不进归档表：触发前后 `EvidenceArchive` 的条目数不变 | 同上 |
| **H7** | 灰盒零位移：`solids` **238/299/379/649/834**、`hotspots` **10/11/13/12/8** 一位不变 | `_mdtest/greybox_check.gd` |
| **H8** | 冒烟：整场 240 帧无 `SCRIPT ERROR`；一张字幕截图（**窗口模式**，不能带 `--headless`） | 命令行 |
| **H9** | **zone 跟着 NPC 走**：读 `data/npc.json`，对 6 条有载体的 zone，算同帧对应两人中点，与 `zone.at` 的距离 ≤ 8px；第 6 条（a4 田边）在例外表里单独列出，必须恰好是唯一例外 | `_mdtest/hearsay_check.gd` |

**H7 是本线的守门员**：只要数字动了，说明你改了 `shapes`/`hotspots`，立刻回滚重做。
**H9 是防漂移的**：将来谁把 NPC 挪了，H9 会立刻红，逼着同步改 zone，而不是让声音和人对不上。

## §7 文件白名单

```
data/frames.json              只加 "hearsay" 键（每帧）
scripts/hearsay.gd            新建
scripts/main.gd               只加 §5 那 4 处
_mdtest/hearsay_check.gd      新建
docs/FEEDBACK-hearsay-exec.md 新建
_mdtest/hearsay_shot/*.png    字幕截图
```

**不许碰**：`data/npc.json`（只读）、`scripts/world_view.gd`、`player.gd`、`hud.gd`、`frame_data.gd`、`timeline.gd`、`evidence_archive.gd`、`ending_*.gd`、`scenes/**`、`assets/**`、`project.godot`、`docs/**`（除反馈）。

## §8 与音效线（A1）的接口

A1 交付后这里会加两处，**本线先留注释不接线**（音效单例还没入库，import 不存在的单例＝起不来）：

```gdscript
# TODO(audio): A1 交付后 → Aud.play("text_blip")（逐字时每 3 字一次）
# TODO(audio): A1 交付后 → 旁听期间环境底噪 -6dB
```

## §9 环境（**v2 已改，照抄**）

`& $g ...` 和 `Start-Process -RedirectStandardOutput` 在这台机器上都会报 `Access is denied`。**唯一能用的姿势**是 `cmd /c` + 重定向到文件：

```powershell
$g = "D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"

# 1) 旁听检查（headless）
cmd /c "`"$g`" --headless --path . -s res://_mdtest/hearsay_check.gd > lab\_out_hearsay.txt 2>&1"
Get-Content lab\_out_hearsay.txt | Select-String 'DONE|FAIL'

# 2) 灰盒（headless）
cmd /c "`"$g`" --headless --path . -s res://_mdtest/greybox_check.gd > lab\_out_greybox.txt 2>&1"
Get-Content lab\_out_greybox.txt | Select-String 'REACH_OK|UNEXPLAINED|FRAME\['

# 3) 冒烟 + 截图（窗口模式，没有 --headless）
cmd /c "`"$g`" --path . --quit-after 240 > lab\_out_smoke.txt 2>&1"
```

- 看关键字不看退出码；控制台是 GBK，**只 grep 英文关键字**。
- `ERROR: Failed to open 'user://logs/...'`、`Failed to read the root certificate store` 是沙箱噪声，**不是你的 bug**，别去修。
- `git add` 只加白名单，**不 push**。

## §10 交付

`docs/FEEDBACK-hearsay-exec.md`，格式照 `docs/FEEDBACK-house-art-a4a5-exec.md`。
额外回答一句：**你在游戏里从「走到井边」到「听见」之间等了多久**（秒）。设计上应该是「踏进半径就开始出声」，如果实测要等一秒以上，那是做错了。

再答一句：**H8 那张截图里，字幕块有没有压住玩家/NPC**（底部居中，玩家常在画面中下部）。压住了就说，我调位置。