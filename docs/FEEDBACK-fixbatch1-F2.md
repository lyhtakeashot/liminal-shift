# F2 · 真假《水簿》按历史时期分开显示（执行反馈）

> 执行：子代理 f2-diary，2026-11-27。任务书 `docs/PROMPT-fixbatch1-exec.md` §通用铁律 + §F2。
> 父提交 `bacf7f3`。本文件与代码同一笔提交，只 `git add` 白名单 5 个文件，未 push。

---

## 0. 一句话结论

**翻开哪本书由「年代」决定，不再由代码常量决定。**

| 帧 | 年份 | 柜上有什么 | 界面 |
|---|---|---|---|
| A1 `a1_1926` | 1926 | 只有假本（誊清本） | **单页**：左页「假本 · 誊清」，右页一页空白 + 标题「原稿缺损」 |
| A2 `a2_1951` | 1951 | 只有假本（换了硬壳） | **单页**：同上 |
| A3 `a3_1976` | 1976 | 假本还在 + 真本已从暗龛出土 | **双本**：左「假本 · 誊清」/ 右「真本 · 原稿」，一起翻页对照 |
| A4/A5 | 2001/2026 | 柜上没有可检视的书热点 | 不变（本来就没有） |

改动前：`diary_view._ready()` 恒 `show_pair(DiaryTexts.mill_pair())`，`main.gd` 的门禁只认 `diary=="mill"`，三个年代的帧表里 `diary` 全是 `"mill"` ⇒ 1926 年一按 E 就能看到真本原稿（连涂改都看得见），叙事泄露。

---

## 1. 逐帧依据（只从仓库里读，没有一处是我编的）

每帧一句，出处一律带行号：

- **A1 1926 = 假本，单页。** `docs/story.md:348-357` §5.6 表写「磨坊是磨坊，**还没有暗龛**」「真《水簿》**沈万山随身带着**，天天记」——真本不在磨坊，玩家能翻到的只有柜台那本；`scripts/diary_texts.gd:11` 的原注释也写明 `FAKE_MILL` 是「A1–A2 玩家翻到的给官家看的那本」。
- **A2 1951 = 假本，单页。** 同表写「账房新砌出暗龛，**里面空着**」「（真本）仍在沈万山身上。他这一年停笔，但没把它放进龛里」——真本还是不在现场；`docs/story.md:319-330` §5.3 的揭晓节奏也是「A2 拿到假本续记」。
- **A3 1976 = 双本对照。** 同表写「同一个暗龛，沈德昌挖地基时**从里面挖出真本**」——到这一帧真本才第一次出现在玩家面前，而柜上那本旧油纸本（`data/frames.json` 该帧 hotspot 文本：「格子还压着一卷油纸。纸边脆了，一碰掉渣」）也还在 ⇒ 这才有「两本对着读」的场面。
- **A2 的摘要措辞**：`docs/story.md:359` 明写「**A2 空龛是一次暗示，不是答案**」⇒ 1951 那年的证物摘要**不许**出现「暗龛是空的」这类点破的话，单页摘要只说「柜上只有这一本，没有别的本子可以对」。
- 假本 / 真本的物理特征取自 `docs/story.md:297-306` 表：假本＝柜台随手翻、好纸硬壳、字迹极整齐像誊抄；真本＝墙基暗龛油布包、糙纸线装、**有涂改**。这条直接落成了 D1 的断言（A3 右页有 strike 段、左页没有）。
- 查过但**没有**给出可见时点的：`docs/npc.md`（只有 378 / 386 / 485 行提到暗龛与水簿，说的是谁知道这事，不是哪年能被看见）。没有冲突。

---

## 2. 改了什么（全部落在白名单内）

| 文件 | 规模 | 说明 |
|---|---|---|
| `scripts/diary_texts.gd` | +43 | 新增 `mill_fake_only()`（:100）、`book(book_id)`（:108）、`mill_fake_evidence(year)`（:143）；原有 `mill_pair()` / `mill_evidence()` 一个字没动 |
| `scripts/diary_view.gd` | +120 / −3 | 单页模式 + 按 book id 分流 + 关闭态 E 兜底（见下） |
| `data/frames.json` | **+2 / −2** | 只改 `frames[0].hotspots[4].diary` 与 `frames[1].hotspots[4].diary`：`"mill"` → `"mill_fake"`。A3 保持 `"mill"` |
| `_mdtest/diary_check.gd` | 新建 | 门禁 D1（+ 顺手出 D4 截图） |
| `docs/FEEDBACK-fixbatch1-F2.md` | 新建 | 本文件 |

`scripts/main.gd` **一个字节没碰**（不在白名单，见 §4）。

### 2.1 单页模式的判定口径只有一条

`diary_view.gd:131` —— **`show_pair(fake, "")`（右页原文是空串）就是单页**。
`_single` 只由 `show_pair()` 写，别处只读（`is_single()`），不许再存第二份状态。
单页时右页 `set_page(_right_title, true, [])`：**一个段都不灌**，`DiaryPage` 自己会吐一张「1 / 1」的空纸 —— 绝不伪造真本内容（`diary_view.gd:139-141`）。

翻页也跟着收口：`turn()`（:292）在单页模式下**不让右页跟着翻**，否则会翻出「2 / 1」这种鬼页。

### 2.2 「书 id → 内容」只有一个分流点

`DiaryTexts.book(book_id)`（`diary_texts.gd:108`）：`"mill"` → 双本，`"mill_fake"` → 单页，认不出的 id → 空字典（**不开空书**）。
`diary_view.try_open_at(tl)`（:197）是唯一调用方，并且顺序与 `main.gd:278-284` 的 E 键优先级一致：**旁听优先 → 书 → 检视**（`diary_view.gd:206-211` 照抄了「旁听范围内的 E 归旁听」这条）。

### 2.3 为什么开书路径有一段写在视图里（而不是 main.gd）

`scripts/main.gd:169` 的门禁是写死的：

```gdscript
if String(h.get("diary", "")) != "mill":
    return false
```

A1/A2 的数据变成 `"mill_fake"` 之后，`main.gd` 不会开书，会落到 `_do_inspect()`。`main.gd` 不在本次白名单 ⇒ `diary_view._try_open_from_world(event)`（:250）自己兜底：关闭态按 E，脚下是**非 `"mill"`** 的书就自己翻开。

**`"mill"` 一律 return，仍旧走 main.gd 原路**（`diary_view.gd:266`）—— 所以 A3 的行为逐字节没变，也不会出现两份开书实现。开完书之后同一帧 `main.gd` 的 `_process` 会撞上 `main.gd:260-265` 的「书开着 → 停世界 + return」，不会接着跑 `_do_inspect()`（这条**有断言**，见 §3 的 SHOT 两行，real_E 实测）。

### 2.4 证物摘要也按时期分开（但仍是同一张卡）

`collect_copy(year)`（:277）单页收 `mill_fake_evidence`、双本收 `mill_evidence`。两者的 `key` 都是「《水簿》」——同一件物件同一张卡，按年代追加观察（`evidence_store.gd:102-128` 的三态）。单页摘要的措辞：

> 磨坊柜台上的誊清本，字迹整齐得不像日常记账。柜上只有这一本，没有别的本子可以对。

**不提暗龛、不提对照**（理由见 §1 最后一条）。双本摘要保持原样（「墙基暗龛里的原稿有四处涂改。两本对照可读。」）。

---

## 3. 门禁实测

### D1 `diary_check` —— PASS（`DIARY_CHECK_DONE fails=0`）

headless **46 PASS / 0 FAIL**；窗口模式同一套 + 4 条截图断言，**50 PASS / 0 FAIL**。关键行：

```
PASS D1-1 frame#0 a1_1926 的日记热点 = mill_fake（期望 mill_fake）
PASS D1-1 frame#1 a2_1951 的日记热点 = mill_fake（期望 mill_fake）
PASS D1-1 frame#2 a3_1976 的日记热点 = mill（期望 mill）
D1-1 三帧实际值：["mill_fake", "mill_fake", "mill"]
PASS D1-2 A1 1926 只摊开 1 张纸（实际 1）
PASS D1-2 A1 右页一个段都没有（不伪造真本内容）
PASS D1-2 A1 右页是一张空白纸（1 / 1）
PASS D1-3 A2 1951 只摊开 1 张纸（实际 1）
PASS D1-4 A3 1976 摊开 2 张纸（实际 2）
PASS D1-4 A3 右页有涂改（strike 段）——真本的特征
PASS D1-4 A3 左页没有涂改——假本的特征
PASS D1-6 左页被压小后有多页可翻：3 页
PASS D1-6 右页（空白页）不跟着翻，仍在第 1 页（1 / 1）
PASS D1-7 单页摘要不提「暗龛」（A2 空龛是暗示不是答案，story.md:359）
PASS D1-8 A1 按 E 能翻开（main.gd 门禁不认 mill_fake，由视图兜底）
PASS D1-8 A3 的 E 不由视图接管（mill 仍走 main.gd 原路）
PASS D1-8 离书很远按 E 不开书
DIARY_CHECK_DONE fails=0
```

**这套断言用的是真帧表 + 真 Timeline**（`res://data/frames.json`），不是替身：「哪一帧给哪本书」就写在帧表的 hotspot 里，用替身等于绕过被测对象。
翻开书会入档（`EvidenceStore.save()`），所以脚本**测前快照、测后还原**两处存档（`user://evidence_archive.json` 与 `res://.evidence_archive.json`），跑完打印 `ARCHIVE_RESTORED`。实测跑完 `user://` 那份仍是 2013 字节 / mtime 2026-11-24，`res://.evidence_archive.json` 不存在（跑中间产生过，已被删除）。

### D2 `data/frames.json` 结构 diff —— PASS（只有 diary 叶子）

```
字节级：原 219183 字节 / 12228 行，新 219193 字节 / 12228 行
  内容有变化的行： [3269, 6566]
结构 diff（2 条）：
  /frames/0/hotspots/4/diary：'mill' -> 'mill_fake'
  /frames/1/hotspots/4/diary：'mill' -> 'mill_fake'
F2_FRAMES_PATCH_OK
```

`git diff --stat data/frames.json` = **2 insertions(+), 2 deletions(-)**，diff 里只有那两行。

> ⚠️ **为什么是「文本级定点替换」而不是 `json.load → json.dump`**：这个文件的序列化**不是** Python `json.dump` 的任何产物 —— 它把短数组写在行内（`"at": [464, 256],`）。`indent=1/2/4/None` 全试过，`indent=2` 会给出 219435 字节 / 12249 行，diff 全是 `"at": [...]` 被展开成四行。`json.dumps` 没有「短容器行进内联」的档位 ⇒ **任何 dump 都复现不了原文件**，只能改文本。脚本 `lab/_f2_frames_patch.py`（默认 dry-run，`--write` 才落盘）做的校验：三行行号 3269/6566/9688 → 用「下一行必须是该帧 hotspot 的 text」做帧归属指纹（逐帧不同，三处全 OK）→ 写盘后按字节 diff 证明只动 3269/6566 两行 → 结构 diff 仅 2 条 diary 叶子 → 三个叶子值分别为 mill_fake/mill_fake/mill。

### D3 六套回归 + greybox 基线 —— 全绿，基线逐位不变

```
FRAME[0] a1_1926 year=1926 solids=238 hotspots=10
FRAME[1] a2_1951 year=1951 solids=299 hotspots=11
FRAME[2] a3_1976 year=1976 solids=379 hotspots=13
FRAME[3] a4_2001 year=2001 solids=649 hotspots=12
FRAME[4] a5_2026 year=2026 solids=834 hotspots=8
REACH_MAP={ "standable": 15101, "to_a5": 13613, "blocked_at_step": [145, 155, 793, 395], "band_total": 288, ... }
SPACE_MOVE_DX=40.0 (期望 40)
WALL_STOP_Y=880.0 (磨坊南墙前，期望 864~880)
UNEXPLAINED_BLOCKS=0
REACH_OK=true
```

| 套件 | 结果 |
|---|---|
| `greybox_check` | `REACH_OK=true` / `UNEXPLAINED_BLOCKS=0`，五个 solids、hotspots、standable、to_a5、blocked_at_step、band_total、SPACE_MOVE_DX、WALL_STOP_Y **全部与基线逐位相同** |
| `camera_check` | `CAMERA_CHECK_DONE fails=0` |
| `display_check` | `CONTENT_SCALE_MODE=1 / ASPECT=1 / SIZE=(1280,720)`、`默认纹理过滤=0`、`STRETCH_SCALE_MODE=0` 全部符合期望 |
| `hud_layout_check` | `HUD_CHECK_DONE fails=0` |
| `asset_draw_check` | `ASSET_DRAW_CHECK_DONE fails=0` |
| `sort_check` | `SORT_CHECK_DONE fails=0` |

另外把**与本次改动直接相邻**的老套件也跑了一遍，确认没被碰坏：

- `diary_render_check`（双本渲染 / 键位 / 点箭头）：`DIARY_RENDER_CHECK_DONE fails=0`。它 `_view_smoke()` 里断言 `_ready()` 之后右页就有段数据 —— 因为默认仍是双本，所以照样绿。

### D4 两张截图（非 headless，**真按 E** 打开的）

```
SHOT frame=0 via=real_E open=true mode=单页 pages=1
PASS SHOT[0] 翻书那一刻按证物入档了（卡 key=《水簿》）
PASS SHOT[0] main.gd 的 _do_inspect 没跟着跑（没有多出的裸「水簿」卡）
saved res://lab/_shots/f2_diary_a1_1926.png (1280, 720)
SHOT frame=2 via=real_E open=true mode=双本 pages=2
saved res://lab/_shots/f2_diary_a3_1976.png (1280, 720)
```

- `lab/_shots/f2_diary_a1_1926.png`：左页「假本 · 誊清」有正文，右页一页空白只顶着「原稿缺损」，两页都是「1 / 1」（没有第二页可翻）。
- `lab/_shots/f2_diary_a3_1976.png`：左页假本干干净净，右页「真本 · 原稿」上有删除线与暗红改正（三石二斗→三石、在闸下、三十）。

`via=real_E` 意思是这两张图是 `Input.parse_input_event(KEY_E)` 走**真输入链路**开出来的（A1 走视图兜底、A3 走 `main.gd` 原路），不是直接调 API 摆出来的。

---

## 4. 必须由 lead 另派的（不在我的白名单里）

### 4.1 `scripts/main.gd` 的正规补丁（建议，非必须）

现在 A1/A2 能开书靠 `diary_view._try_open_from_world()` 兜底，能跑、有断言，但**顺序上不如 main.gd 自己做干净**。建议把 `scripts/main.gd:160-179` 的 `_try_open_diary()` 换成：

```gdscript
func _try_open_diary() -> bool:
	# 脚下有书就翻开（书 id → 内容的分流全在 DiaryView 里，这里不再认具体 id）
	if not diary.try_open_at(tl):
		return false
	_set_hud_hidden(true)
	Aud.play("ui_toggle")
	return true
```

好处：① `main.gd` 不再知道 `"mill"` 这个字符串；② 翻书音效 / 藏 HUD 回到一处；③ 落完之后 `diary_view._try_open_from_world()` 留着一句话不会重复开书（`try_open_at` 首行 `if open: return false`），可以先不动它，日后再删。

### 4.2 `_mdtest/ending_wire_check.gd` 会红 2 条（**新增**，需认同口径后改它）

改动前它就已经红 3 条（**存量问题，不是这次引入的**，我用 `git show HEAD:data/frames.json` 换回去实测过）：

```
FAIL a1_1926 水簿热点在账桌北头柜格 (1328.0, 496.0)   ← 存量
FAIL a2_1951 水簿热点在账桌北头柜格 (1392.0, 496.0)   ← 存量
FAIL a3_1976 水簿热点在账桌北头柜格 (1392.0, 496.0)   ← 存量
ENDING_WIRE_CHECK_DONE fails=3        （HEAD 的 frames.json）
```

它的 `const BOOK_POS` 写死 `y=496`，而帧表里水簿热点实际在 `y=560`（A1 x=1328，A2/A3 x=1392）。改完数据后变成 5 条：

```
FAIL 只有三帧带 diary=mill（实际 ["a3_1976"]）        ← 本次新增
FAIL 带书热点的正好是 A1/A2/A3（实际 ["a3_1976"]）   ← 本次新增
ENDING_WIRE_CHECK_DONE fails=5      （本分支）
```

修法（建议 lead 另派或并到自己的批里）：把 `BOOK_POS` 改成读帧表（`y=560`），并把两处 `diary == "mill"` 的判断改成 `diary != ""`；`ending_wire_check.gd:163/190/197/526` 那几处都写死了 `"mill"`。

---

## 5. 没做到的 / 留给后面的人

1. **A2 的「假本续记」没有正文。** `docs/story.md:319-330` 说 1951 是「拿到假本**续记**」（沈守业接着写），但 `diary_texts.gd` 的 `FAKE_MILL` 只有 1926 那几篇，A2 翻开看到的还是同一篇。这属内容线（要写新正文），不是界面能决定的 —— 我没有自己编 1951 的条目。
2. **单页模式右页只是「一页空白 + 原稿缺损」。** 视觉上还可以更进一步（做旧成缺页 / 撕角 / 干脆把单页居中只留一张纸），但那要动 `diary_page.gd` 的画法（不在白名单）。现在的口径是「**不显示任何真本内容**」，用户抱怨的那件事已经解决了。
3. **A4/A5 没有书热点**，所以「2001 年之后书在哪」不归 F2 管；真本在 A5 早已不在现场（`story.md:348-357`），将来若要让它出现在别处（比如证物档案 / 结局对质），走的是另一条线。
4. `data/frames.json` 里 A2 的热点文本仍写「换成了硬壳账簿。翻开一页，字迹比记忆里那份细。」—— 这里「记忆里那份」在 A2 玩家还没见过真本，措辞略显突兀。但那是热点检视文本，不属 F2 的写权限（`text` 不是 `diary` 键），留给文案线。