# 反馈 · 旁听字幕系统（H1–H9）

> 执行线交付于 2026-11-27，任务书 `docs/PROMPT-hearsay-exec.md`（v2，2026-11-27 15:05 签发）。
> **结论：7 条 zone 全部落地、台词与 `docs/npc.md` §5.5 逐字对锚（含标点）、H1–H9 全绿、六套检查数字一位未动、白名单外零改动。**
> 需报备 3 项：① 逐字速度的真凶是「这个节点自己没有 `_process` ⇒ `get_process_delta_time()` 恒为 0」，已改成挂钟测速（§7.1）；② `main.gd` 4 处的实际落点（§3）；③ a4 田边是 H9 的唯一例外，实测差值 1396.3px，与任务书预期一致（§4 H9）。

---

## §1 数据：`data/frames.json` 只加了 `"hearsay"`

`git diff --numstat` = **`87 0`**（纯增行，零删除）。每帧新增的键结构（下面是 a5_2026 那条，`lines` 里的标点就是原文）：

```json
"hearsay": [
  { "who": "路口", "at": [2048, 1664], "radius": 96,
    "lines": ["甲：这路口老塌。", "乙：年年补，年年塌。", "甲：邪门。", "乙：邪门。"] }
]
```

`who` 是这条 zone 的名字（与本表 §1.1 的「名字」列一致），不是 NPC 姓名——`data/npc.json` 里那 12 个 NPC 本来就只有 `id`/`pos`/`facing`，没有名字，本次也没给它加字段。

- 逐帧条数：`a1_1926 ×1`、`a2_1951 ×2`、`a3_1976 ×1`、`a4_2001 ×2`、`a5_2026 ×1` = **7 条**。
- **`shapes` / `hotspots` 一个字节没动**，验法不是肉眼：把 `git show HEAD:data/frames.json` 与工作区逐帧 `json.dumps(sort_keys=True)` 深比较 —— `frame ids equal: True`、`top-level new keys: []  removed: []`、每帧新增键集合**恰好** `['hearsay']`、`bad: 0`。

### 1.1 七条 zone（圆心直接抄任务书 §3，来源＝该场景两个 NPC 的中点）

| # | 帧 | 名字 | `at` | `radius` | 同帧两人中点（`data/npc.json`） | 差 |
|---|---|---|---|---|---|---|
| 1 | `a1_1926` | 坝上 | `[464, 256]` | 72 | `[512,256]`+`[416,256]` → `[464,256]` | 0.0px |
| 2 | `a2_1951` | 老井边 | `[2048, 832]` | 72 | `[2048,768]`+`[2048,896]` → `[2048,832]` | 0.0px |
| 3 | `a2_1951` | 田边 | `[4032, 512]` | 72 | `[4032,448]`+`[4032,576]` → `[4032,512]` | 0.0px |
| 4 | `a3_1976` | 田边 | `[4032, 512]` | 72 | `[4032,448]`+`[4032,576]` → `[4032,512]` | 0.0px |
| 5 | `a4_2001` | 超市工地外 | `[2816, 1184]` | 72 | `[2816,1120]`+`[2816,1248]` → `[2816,1184]` | 0.0px |
| 6 | `a4_2001` | 田边 | `[4040, 512]` | 72 | **现场没有 NPC**（例外表） | — |
| 7 | `a5_2026` | 路口 | `[2048, 1664]` | 96 | `[2048,1600]`+`[2048,1728]` → `[2048,1664]` | 0.0px |

`data/npc.json` **只读**，本次零改动（`git status --short data/npc.json` 无输出）。没有为了凑坐标挪任何一个 NPC，也没有为了避开实心道具挪 zone 圆心——井台/槐树/坝体下埋圆心是预期形态，判定用「距离 ≤ r」，不要求圆心可达（H4 的瞬移就是测试手段，游戏里玩家站在半径内的空地上即可）。

---

## §2 呈现：`scripts/hearsay.gd`（237 行，新建）

| 任务书 §4 要求 | 实现 | 落在哪 |
|---|---|---|
| 底部居中、宽 520 | `BOX_W=520`，`x = (视口宽−520)/2`，`y = 视口高−BOTTOM_GAP−框高` | `const BOX_W`、`_layout()` |
| 最多 4 行 | 行高 `LINE_H=28`，框高按 `min(lines.size(),4)` 算 | `const LINE_H` |
| 逐字、每行约 0.28s | 每行 `LINE_TIME=0.28`，按 `frac = _line_t/LINE_TIME` 取 `substr` | `const LINE_TIME`、`_tick_visual()`、`_draw()` |
| 出完保持 | `_line_i` 走完不清 `_lines`，`_alpha` 停在 1.0 直到走出半径 | `_tick_visual()` |
| 甲/乙两色 | 首字为「甲」→ `COL_A(0.88,0.86,0.78)`（同 HUD 正文色），否则 `COL_B(0.70,0.68,0.61)` | `const COL_A/COL_B` |
| 走出半径 0.25s 淡出 | `_showing=false` 后 `_alpha` 按 `FADE_TIME=0.25` `move_toward 0`，台词不再往下出 | `const FADE_TIME` |
| 冷却 1.5s | 走出即 `_cool=1.5`；冷却内走回不重播；站里面等冷却过完也不响 | `const COOLDOWN` |
| 字体沿用 hud.gd | `var font: Font = ThemeDB.fallback_font`，**没有 `FontFile.new()`** | 第 45 行 |
| 只在空间轴可听 | `int(tl.axis) != int(Timeline.Axis.SPACE)` → `hide_now()`（不打淡出，立刻闭嘴） | `update()` |
| 接口 | `update(tl)` / `is_showing()` / `hide_now()`，另有 `current_zone()` 供测试/调试 | 同名函数 |

框底还留了 40px（`BOTTOM_GAP`）给 HUD 底部提示条，两者不重叠（见 §6.2 截图）。

---

## §3 `scripts/main.gd` 只加 4 处（`git diff --numstat` = `12 0`，零删除）

| # | 落点（新行号） | 加在哪个符号旁边 | 加的原文 |
|---|---|---|---|
| 1 | `scripts/main.gd:21` | `const DiaryView = preload(...)` 之后、`const DiaryTexts` 之前 | `const Hearsay = preload("res://scripts/hearsay.gd")` |
| 2 | `scripts/main.gd:49` | `var outro: Control = null` 之后 | `var hearsay: Control = null`（带一行行尾注释） |
| 3 | `scripts/main.gd:131-133` | `_make_outro()` 里 `ending_form.exit_chosen.connect(Callable(outro, "play"))` 之后 | `hearsay = Hearsay.new()` / `hearsay.name = "Hearsay"` / `add_child(hearsay)`（建在最后 ⇒ 画在最上层，盖住世界不盖面板时才被判掉） |
| 4 | `scripts/main.gd:177-180` | `_process(delta)` 里 `var tl = ...` + `if tl == null: return` 之后、**「世界停」那条 early-return 之前** | `if hearsay != null: hearsay.update(tl)` |

- 第 4 处**变量名就是 `tl`，与任务书一致，没有改名、没有动结构**。放在「世界停」return 之前是有意的——旁听要能边走边听；而「世界停时闭嘴」不靠这里的 return，靠 `hearsay.update()` 内部读 `hud.visible`（主流程停世界时会把 HUD 藏起来，借用那个既有信号，不另建一套暂停标志）。
- `scripts/main.gd` 动手前 `git status --short scripts/main.gd` **无输出**（干净、没人占锁），改完依旧只有这 12 行新增。

---

## §4 H1–H9 实测（照抄输出，不是「PASS」两个字）

### H1 · 七条全部就位

```
H1 七条全部就位（A1×1 / A2×2 / A3×1 / A4×2 / A5×1，每帧 hearsay 是数组）
  OK   FRAME a1_1926 hearsay=1（期望 1）
  OK   FRAME a2_1951 hearsay=2（期望 2）
  OK   FRAME a3_1976 hearsay=1（期望 1）
  OK   FRAME a4_2001 hearsay=2（期望 2）
  OK   FRAME a5_2026 hearsay=1（期望 1）
  OK   合计 7 条（实际 7）
```

### H2 · 每条 3–4 行、每行 ≤ 24 字

```
H2 每条 3–4 行、每行 ≤ 24 字
  OK   7 条全部 3–4 行且每行 ≤24 字（越界 0 处）
```

### H3 · 逐字锚点（7 个首行写成 `const`，字符串相等；再反向解析 `docs/npc.md` 整段比对）

```
H3 逐字锚点：7 条首行 == docs/npc.md §5.5
  OK   docs/npc.md 抽出 7 段旁听（实际 7）
  OK   锚点 1 首行 == const：甲：沈家赔了三十块洋钿。
  OK   锚点 1 整段 == docs/npc.md「A1 · 1926 · 坝上 —— 陆文之死（当场：赔偿）」（4 行）
  OK   锚点 2 首行 == const：甲：民国十五年那场大水，你还记得？
  OK   锚点 2 整段 == docs/npc.md「A2 · 1951 · 老井边 —— 陆文之死（天灾化）」（4 行）
  OK   锚点 3 首行 == const：甲：西头两户为地界打起来了。
  OK   锚点 3 整段 == docs/npc.md「A2 · 1951 · 田边 —— 激情案样本（细节全对）」（4 行）
  OK   锚点 4 首行 == const：甲：老辈子的事，谁还记得。
  OK   锚点 4 整段 == docs/npc.md「A3 · 1976 · 田边 —— 陆文之死（遗忘化）」（4 行）
  OK   锚点 5 首行 == const：甲：这地基底下好像有东西。
  OK   锚点 5 整段 == docs/npc.md「A4 · 2001 · 超市工地外 —— 陆文之死（迷信化）」（4 行）
  OK   锚点 6 首行 == const：甲：邻村为水渠打人那事，你还记得？
  OK   锚点 6 整段 == docs/npc.md「A4 · 2001 · 田边 —— 激情案样本（细节全对）」（4 行）
  OK   锚点 7 首行 == const：甲：这路口老塌。
  OK   锚点 7 整段 == docs/npc.md「A5 · 2026 · 路口 —— 陆文之死（邪门化）」（4 行）
```

双重锚点：`const` 那 7 行是防「日后有人顺手改数据」的；反向解析 `docs/npc.md` 是防「当初抄错了」。两条都过，才说明逐字一致（含标点：`？`、`。`、`，` 都是全角，与原文一致）。

### H4 · 走近触发（7 条都验）

```
H4 走近触发：瞬移到圆心 → is_showing() == true（每条都验）
  OK   a1_1926 / 坝上 @ [464, 256] → 听得见
  OK   a2_1951 / 老井边 @ [2048, 832] → 听得见
  OK   a2_1951 / 田边 @ [4032, 512] → 听得见
  OK   a3_1976 / 田边 @ [4032, 512] → 听得见
  OK   a4_2001 / 超市工地外 @ [2816, 1184] → 听得见
  OK   a4_2001 / 田边 @ [4040, 512] → 听得见
  OK   a5_2026 / 路口 @ [2048, 1664] → 听得见
  OK   判定用「距离 ≤ r」，不要求圆心可达（H4 瞬移是测试手段）
```

### H5 · 时间轴不触发（5 帧都验）

```
H5 时间轴不触发：tl.axis = TIME 时 is_showing() == false（5 帧都验）
  OK   FRAME[0] a1_1926 axis=TIME → 不出声
  OK   FRAME[1] a2_1951 axis=TIME → 不出声
  OK   FRAME[2] a3_1976 axis=TIME → 不出声
  OK   FRAME[3] a4_2001 axis=TIME → 不出声
  OK   FRAME[4] a5_2026 axis=TIME → 不出声
```

### H6 · 不进归档表

```
H6 不进归档表：触发前后 EvidenceArchive 条目数不变
  OK   卡片数 0 → 0（不变）
  OK   观察数 0 → 0（不变）
```

（测试里先把玩家塞进 `a4_2001/超市工地外` 听完整条，再读 `EvidenceArchive.count()` / `observation_count()`；前后都是 0。）

### H7 · 灰盒零位移（`_mdtest/greybox_check.gd`）

```
FRAME[0] a1_1926 year=1926 solids=238 hotspots=10
FRAME[1] a2_1951 year=1951 solids=299 hotspots=11
FRAME[2] a3_1976 year=1976 solids=379 hotspots=13
FRAME[3] a4_2001 year=2001 solids=649 hotspots=12
FRAME[4] a5_2026 year=2026 solids=834 hotspots=8
REACH_MAP={ "standable": 15101, "to_a5": 13613, "blocked_at_step": [145, 155, 793, 395], "band_total": 288, "band_full": 288, "band_ratio": "100%", "ratio": "90%" }
UNEXPLAINED_BLOCKS=0
REACH_OK=true (期望 true：卡点全部可解释)
```

`solids` 238/299/379/649/834、`hotspots` 10/11/13/12/8 —— 与基线**一位不差**。

### H8 · 冒烟 240 帧 + 窗口模式截图

冒烟（**窗口模式**，`--quit-after 240`）：

```
cmd /c "`"$g`" --path . --quit-after 240 > lab\_out_smoke.txt 2>&1"
exit=0
---- SCRIPT ERROR count:
0
---- WARNING-ish:
（除沙箱噪声外无输出）
```

截图探针（窗口模式，`lab/_hearsay_shot.gd`，**不是白名单文件，未入库**）：

```
FPS_AT_START=... main_dt=0.0080 hearsay_dt=0.0080
FRAME index=1 id=a2_1951
PROBE_OUTSIDE showing=false (期望 false)
HEARSAY_LATENCY_MS=6 frames_waited=1 showing=true
SHOT a2_well_typing.png err=0 1280x720 | line_i=0 line_t=0.196 alpha=1.00 showing=true cool=0.00
SHOT a2_well_full.png err=0 1280x720 | line_i=4 line_t=0.000 alpha=1.00 showing=true cool=0.00
FRAME index=3 id=a4_2001
SHOT a4_market_npcs.png err=0 1280x720 | line_i=3 line_t=0.158 alpha=1.00 showing=true cool=0.00
PROBE_DONE showing=true
```

三张图（1280×720，`_mdtest/hearsay_shot/`）：

| 文件 | 拍的是什么 |
|---|---|
| `a2_well_typing.png` | A2·1951 老井边，第一行逐字到一半（`甲：民国十五年那场大水`，12 字出了 10 字） |
| `a2_well_full.png` | 同上，四行全出完并保持（`line_i=4`） |
| `a4_market_npcs.png` | A4·2001 超市工地外，画面里**两个 NPC 都在**，字幕块压不压人见 §6.2 |

### H9 · zone 跟着 NPC 走（6 条有载体的 zone，容差 8px；第 6 条必须恰好是唯一例外）

```
H9 zone 跟着 NPC 走：6 条有载体的 zone 与「同帧两人中点」距离 ≤ 8px
  OK   1 a1_1926/坝上 中点差 0.0px ≤ 8
  OK   2 a2_1951/老井边 中点差 0.0px ≤ 8
  OK   3 a2_1951/田边 中点差 0.0px ≤ 8
  OK   4 a3_1976/田边 中点差 0.0px ≤ 8
  OK   5 a4_2001/超市工地外 中点差 0.0px ≤ 8
  OK   7 a5_2026/路口 中点差 0.0px ≤ 8
  OK   超标 zone 恰好 1 条（实际 1）
  OK   唯一超标的是例外（6 a4_2001/田边，差 1396.3px：现场没有 NPC）
```

六条全部 **0.0px**（不是「小于 8」而是精确相等），说明 zone 圆心就是 NPC 中点原样抄过来的；`a4_2001/田边` 差 1396.3px 且被识别为例外——**没有动 `data/npc.json` 去凑它**。

### 附：X1–X6（冷却与边界，参考项，不计 H）

```
X  冷却与边界（参考项，不计 H）
  OK   X1 圆心触发
  OK   X2 走出半径立刻 is_showing()==false（画面随后 0.25s 淡出）
  OK   X3 冷却 1.5s 内走回不重播
  OK   X4 站在里面等冷却过完仍不响（要走出再走进）
  OK   X5 冷却后走出再走进 → 重播
  OK   X6 切时间轴立刻闭麦
HEARSAY_CHECK_DONE fails=0 warns=0
```

---

## §5 六套检查：改动前 / 改动后逐项对照

| 检查 | 改动前 | 改动后 | 判定 |
|---|---|---|---|
| `greybox_check` `solids` | 238/299/379/649/834 | 238/299/379/649/834 | 一致 ✅ |
| `greybox_check` `hotspots` | 10/11/13/12/8 | 10/11/13/12/8 | 一致 ✅ |
| `greybox_check` `standable` / `to_a5` | 15101 / 13613 | 15101 / 13613 | 一致 ✅ |
| `greybox_check` `blocked_at_step` | `[145, 155, 793, 395]` | `[145, 155, 793, 395]` | 一致 ✅ |
| `greybox_check` `REACH_OK` / `UNEXPLAINED_BLOCKS` | true / 0 | true / 0 | 一致 ✅ |
| `sort_check` | `SORT_CHECK_DONE fails=0` | `SORT_CHECK_DONE fails=0` | 一致 ✅ |
| `asset_draw_check` | `ASSET_DRAW_CHECK_DONE fails=0` | `ASSET_DRAW_CHECK_DONE fails=0` | 一致 ✅ |
| `phasing_check` | `PHASING_CHECK_DONE fails=0 warns=0` | `PHASING_CHECK_DONE fails=0 warns=0` | 一致 ✅ |
| `scene_bake_check` | `SCENE_BAKE_CHECK_DONE fails=0 checks=3046` | `SCENE_BAKE_CHECK_DONE fails=0 checks=3046` | 一致 ✅ |
| `hearsay_check`（本线新增） | 文件不存在，N/A | `HEARSAY_CHECK_DONE fails=0 warns=0` | 新增 ✅ |

改动前那一轮输出在 `lab/_outb_*.txt`（未跟踪），改动后这一轮在 `lab/_out_*.txt`。

---

## §6 §10 的两个问题

### 6.1 从「走到井边」到「听见」等了多久？

**6 毫秒，1 帧。** 探针的做法是：先把玩家放在老井半径外 2px（`r+2`）等半秒，`is_showing()` 为 false；然后一帧之内把位置挪到半径内 2px（`r−2`），从挪动的那一毫秒开始数，直到 `is_showing() == true`。

```
PROBE_OUTSIDE showing=false (期望 false)
HEARSAY_LATENCY_MS=6 frames_waited=1 showing=true
```

也就是**踏进半径的同一帧（下一帧渲染）就开始出声**，冷却只在「走出去再回来」时起作用，绝不会让第一次走近等冷却。设计意图达成，没有任何「等一秒以上」的问题。

### 6.2 截图里字幕块有没有压住玩家 / NPC？

**没有压住。** 三张图都是 1280×720 全窗口，字幕框固定占底部 `y≈547–680`（高 136 = 4 行 × 28 + 上下 padding，底下再留 40px 给 HUD 提示条）：

- `a2_well_full.png`：玩家在画面正中偏下 `y≈355`，两个 NPC 在 `y≈205` 和 `y≈338`，全部在框顶 `y=547` 之上；
- `a4_market_npcs.png`：玩家 `y≈355`，两个 NPC 在 `y≈278` / `y≈412`，同样都在框顶之上；
- 底部 HUD 提示「WASD 走　SHIFT 进时间轴　E 检视」在框底之下 30px，两者不叠。

原因很简单：相机跟着玩家走、玩家基本被钉在画面中心，字幕框在底部 170px 的带子里，中间 200px 的缓冲足够。**唯一会贴上来的是玩家自己主动走到世界最下沿、相机被夹住时**——这需要另开一个相机夹边场景才能验，本次没验（列在 §8）。

---

## §7 报备（踩坑与判断）

### 7.1 逐字速度的真凶：节点没 `_process` ⇒ `get_process_delta_time()` 恒为 0

第一版 `_dt()` 写成：

```gdscript
var d := get_process_delta_time() if is_inside_tree() else 0.0
return d if d > 0.0 else 0.016
```

探针实测 `hearsay_dt=0.0080`（起步帧），而窗口模式无 vsync 时这游戏能跑 150~200fps ⇒ **每帧真实 5~7ms，代码却按 16ms 计**，逐字比真实时间快约 2.5 倍，4 行台词 0.45 秒就出完了。更早一版按「帧数」等 2 秒截图（150 帧 ≈ 0.9 秒）直接把第 4 行截在半截，看起来像「逐字卡死」。

改成**挂钟测两次 `update()` 之间的真实间隔**（`Time.get_ticks_usec()`），并且：

- `is_inside_tree()` 为假（headless 测试里测试器不把节点挂进树）→ 恒回 0.016，**H4–H6/X1–X6 的时序行为一字不变**；
- 间隔 ≤0 或 >0.25s（首帧 / 一次卡顿）→ 回 0.016 兜底，不让一次 hitch 把整段台词跳过去。

改完 `a2_well_full.png` 的 `line_i=4`（四行全出完），1.0 秒时 `line_i=3`（第 4 行逐到 0.158s），与 `LINE_TIME=0.28` 完全对得上。

### 7.2 探针切帧必须走 `step_time()`，不能直接改 `tl.index`

`main.tl.index = 1` 之后 HUD 仍显示 `2026 · a5_2026`、世界仍是 A5 的地图，只有字幕按 A2 播——因为 `frame_changed` 信号没发，`world_view`/`hud` 都没重画。这**是探针的问题，不是产品的问题**，改成 `main.tl.step_time(-1)` 逐步退帧（A5 起点 index 4 → 1）后一切正常。同类教训写进 `_mdtest` 注释里：凡是要「换到第 N 帧」的脚本，都走 `step_time`。

### 7.3 `_mdtest/hearsay_check.gd` 里修过的两处

- `var z := ZONES[i]` 无法从无类型数组推类型 → 全部写 `var z: Dictionary = ZONES[i]`；
- `Dictionary.get_or_add`（4.x 没有这个 API）→ 改 `if not by_frame.has(fid): by_frame[fid] = []`；
- H3 的 doc key 是带「—— 陆文之死（…）」后缀的完整标题，比对时用 `begins_with(前缀)` 而不是相等。

---

## §8 遗留（没做 / 不该我做）

1. **音效未接线**：`hearsay.gd` 里留了两条任务书 §8 指定的注释（`# TODO(audio): A1 交付后 → Aud.play("text_blip")` / `… 环境底噪 -6dB`），单例还没入库，接线会起不来。
2. **相机夹边时的字幕位置没验**：三张截图都是「玩家在画面中心」的常态。若玩家走到世界最下沿、相机被夹住，玩家可能被压到画面底部那块带子里。要验得另造一个夹边场景，超出本线白名单（不能改相机/场景），故只报备不处理。
3. **`lab/` 下的工具未入库**：`lab/_hearsay_apply.py`（从 `docs/npc.md` 抽台词写进 `frames.json`，`--write` 才落盘）、`lab/_hearsay_shot.gd`（截图/延迟探针）。它们不在白名单，**没有 `git add`**，留在工作区供复查。
4. **H9 的 8px 容差没有触发动过坐标**：六条全部 0.0px 命中，不存在「为了迁就容差而挪坐标」的情况；`data/npc.json` 全文件未改。
5. **不做的事**：没有 `git push`；没有 `git add -A`；没有碰 `scripts/world_view.gd`、`player.gd`、`hud.gd`、`frame_data.gd`、`timeline.gd`、`evidence_archive.gd`、`ending_*.gd`、`scenes/**`、`assets/**`、`project.godot`。