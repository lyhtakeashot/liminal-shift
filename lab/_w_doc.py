# -*- coding: utf-8 -*-
import io, re

gate = io.open("lab/_out_l10n.txt", encoding="utf-8", errors="replace").read().split("\n")
gate_lines = [l for l in gate if l.startswith(("PASS ", "FAIL ", "L10N_CHECK"))]

l5 = io.open("lab/_l10n_l5.txt", encoding="utf-8", errors="replace").read()
suites = []
for blk in re.split(r"(?m)^\[(\w+)\]\s*$", l5)[1:]:
    pass
parts = re.split(r"(?m)^\[(\w+)\]\s*$", l5)
for i in range(1, len(parts), 2):
    name, body = parts[i], parts[i + 1]
    m = re.search(r"_CHECK_DONE fails=(\d+)", body)
    if name == "greybox_check":
        ok = "REACH_OK=true" in body
        suites.append((name, "REACH_OK=%s" % str(ok).lower()))
    else:
        suites.append((name, "_CHECK_DONE fails=%s" % (m.group(1) if m else "?")))

suite_tbl = "\n".join("| `%s` | `%s` |" % (n, s) for n, s in suites)

doc = u"""# 英文本地化 · 文本层交付说明（en-text）

日期：2026-11-29　｜　范围：`docs/PROMPT-l10n-exec.md` §0 §1 §3（只做文本层：填表 + 接线 + 门禁）

## 0 结论

- `_mdtest/l10n_check.gd` **L1–L5 全绿**，末行 `L10N_CHECK_DONE fails=0`，进程退出码 0。
- 词表 `scripts/l10n_en.gd` **224 条**；门禁跑 **243 条**文案（205 条中文源逐条过 `l10n_t`/`t_block`，38 条结局区英文态现算）。
- 检视文本**没有开任何豁免**：检视点标题 + 正文（含 a5 新加的「校史室 · 旧账册」）全在 205 条里，缺一条就红。

## 1 门禁输出原文

```
$env:APPDATA="$PWD\\lab\\_userdata"
.\\lab\\_run.cmd lab\\_out_l10n.txt --path . -s res://_mdtest/l10n_check.gd
EXIT=0
GET_CONTENT_FILTER: PASS|FAIL|L10N_CHECK
@@GATE@@
```

（`ERROR: Failed to read the root certificate store` 是沙箱噪声，未列入。）

## 2 L5 的八套回归（`lab\\_l5.cmd` 一次跑完，输出 `lab\\_l10n_l5.txt`）

| 套件 | 结论 |
|---|---|
@@SUITES@@

几何基线三条都在：`"standable": 9665`、`"to_a5": 8177`、`"blocked_at_step": [145, 155, 793, 395]`。

## 3 交付清单

| 文件 | 变化 | 内容 |
|---|---|---|
| `scripts/l10n_en.gd` | 新增 331 行 | 224 条词条，key = 中文原文整串 |
| `scripts/l10n.gd` | 73 → 112 行 | 语言状态改 `static var`，新增 `l10n_t/l10n_block/l10n_set_lang/l10n_toggle/l10n_load` 等静态入口 |
| `scripts/hud.gd` | +8/−5 | 检视框、空间轴/时间轴标签、5 条操作提示 |
| `scripts/diary_view.gd` | +13/−6 | `show_pair()` 里正文过 `t_block`、标题过 `t`，翻页提示 |
| `scripts/ending_report.gd` | +36/−20 | 32 处模板与插值值在 `build()` 内部翻译 |
| `scripts/ending_form.gd` | +19/−14 | 归档表标题/表头/单选标签/合计/页脚；单元格与单选的 `val` 在 draw 处翻 |
| `scripts/ending_outro.gd` | +4/−2 | 出口名 + 「按任意键」 |
| `scripts/title_screen.gd` | +44/−9 | 三个入口 + 代码建语言按钮 + `_refresh_text()` 整页刷新 |
| `_mdtest/l10n_check.gd` | 新增 598 行 | L1–L5 |
| `_mdtest/title_check.gd` | +19/−5 | 两个入口 → 三个入口（见 §6.4） |
| `lab/_l5.cmd` | 新增 12 行 | L5 八套回归的批处理（纯 ASCII） |

## 4 三个必须先讲的技术决定

### 4.1 `-s` 单测里不能写 `L10n.t()`

`godot -s script.gd` 的脚本编译发生在 main loop 建立**之前**，autoload 的全局名还没注册：

```
SCRIPT ERROR: Compile Error: Identifier not found: L10n
   at: GDScript::reload (res://scripts/hud.gd:92)
```

lead 原来直接写的 `L10n.t()` 会让 `hud_layout_check` 之类 preload 这些脚本的套件整体编译失败。所以 `scripts/l10n.gd` 加了**静态入口**：`l10n_t()` 在运行时用 `Engine.get_main_loop().root.get_node_or_null("L10n")` 找节点，找不到就原样返回中文。游戏里 `L10n.t()` 照旧可用；所有被 `-s` preload 的脚本（hud / diary_view / ending_* / title_screen）统一用 `preload("res://scripts/l10n.gd")` + `L10nS.l10n_t(...)`。

### 4.2 结局文案在 `build()` 内部翻，不在 `_draw()` 翻

`ending_form.gd` 的记述区来自 `EndingReport.build()` 产出的 finished 句子（模板已经 `%` 插值完）。在 draw 处包 `t()` 只能查「最早一具：一九二六年。」这种成品串 —— 表里没有，必然回退中文。所以模板翻译 + 插值值翻译都放在 `build()` 里，`_cn()` 在英文态返回阿拉伯数字，`_year_label()` 在英文态直接给年份。

### 4.3 存盘值保持中文，只在渲染时翻

`EndingStore` 的选项串（`激情/蓄谋/放任/无` 等）既是数据也是显示文本，还会写进 `user://ending_form.json`。所以**只在 `_draw()` 里**对 `val` 包 `l10n_t(val)`；存档里永远是中文，切回中文逐字还原（L4 验的就是这个）。

## 5 翻译取舍

### 5.1 计量、纪年、编号

| 中文 | 英文 | 为什么 |
|---|---|---|
| 石（容量） | `dan` | 音译。译成 `picul/bushel` 会引入一个不属于本地的度量衡 |
| 亩 | `mu` | 同上 |
| 卯时 | `the mao hour` | 音译 + `hour`，保留时辰制 |
| 民国十五年 | `the fifteenth year of the Republic` | 配音线反馈：单说 `the fifteenth year` 听不出是哪年 |
| 第七十二万三千零一卷 | `Volume 723001` | 中文数字读法是「卷」的一部分，英文读者要的是一个可以记住的档案号 |
| 一九五一年 | `1951`（记述里）/ 界面里本来就是数字 | 结局记述里 `_year_label()` 在英文态直接给年份，避免 `nineteen fifty-one` 与表格数字打架 |

### 5.2 中文引号里的字：被 L1 逼出来的意译

L1 要求英文态零 CJK，所以「封皮上歪着一个『水』字」这类不能保留原字：

- `封皮上歪着一个「水」字` → `one character sits crooked on the cover: Water`
- `煤饼上印着「县煤建」三个字` → `Three characters are pressed into each briquette: County Coal`

代价：原文「这个字本身就是线索」的味道弱了一层。取的是「读者仍能认出这是封面上的一个字/三个字」这个信息量。

### 5.3 术语表（结局档案腔）

| 中文 | 英文 |
|---|---|
| 起意者 / 动手者 / 算计而未动手者 / 不知情者 | `formed the intent` / `did it` / `planned and did not act` / `did not know` |
| 放任（动机形态） | `reckless disregard` |
| 杀人灭口（案性质） | `silencing a witness` |
| 已归档 / 存疑 | `closed` / `unresolved` |
| 假本 · 誊清 / 真本 · 原稿 | `False copy · fair copy` / `True copy · original` |

`counts_of()` 的字典键（起意者/动手者/…）是**逻辑键**，一律不翻 —— 翻了会破坏 `_build_jia` 的取值。

### 5.4 语气：账本 vs 口语

- 账本/记述/检视文本：短句、过去时、不加形容词（`Bodies buried: three. Not recovered: one.`）。
- 旁听台词：允许缩写与口语（`That's how.`、`Don't bring it up.`），因为那是两个村民在路口说话。
- 人名一律拼音：陆万山 Lu Wanshan / 沈万山 Shen Wanshan / 沈德昌 Shen Dechang / 沈建国 Shen Jianguo / 沈明远 Shen Mingyuan / 周有田 Zhou Youtian。

## 6 我认为翻得最差的 3 句

1. **`乙：可不就是。水嘛，说来就来。` → `B: That's how. Water doesn't knock. It just comes.`**
   `Water doesn't knock` 是英文里不存在的搭配，是为了救「说来就来」硬造的。母语读者会觉得英文在模仿中文，而不是一个人在说话。更好的做法可能是找一个真英语俗语（`Water just shows up.`）并放弃字面对应。
2. **`埋葬人数：%s。未寻获：一（陆文，民国十五年，下游）。` → `Bodies buried: %s. Not recovered: one (Lu Wen, fifteenth year of the Republic, downstream).`**
   中文是四个顿开的短句，括号里是冷冰冰的注记；英文一句长句把节奏抹平了，读起来像法医报告，不像一本手抄账簿。
3. **`五代之中：起意者%s，动手者%s，算计而未动手者%s，不知情者%s。` → `Across five generations: formed the intent, %s; did it, %s; planned and did not act, %s; did not know, %s.`**
   中文四个四字词长度对齐、有法典感；英文四个短语长短参差（`did it` 尤其短），念出来不像同一套术语，像随口换的四种说法。

（备选第四句：`没有人被平反。因为没有人是无辜的。` → `No one was rehabilitated. Because no one was innocent.` —— `无辜` 既指「无罪」也指「不涉事」，英文 `innocent` 只能取前一层，双关塌了一半。）

## 7 按配音线反馈改过的 12 条台词

| 键（中文原文） | 现英文 |
|---|---|
| 甲：民国十五年那场大水，你还记得？ | A: You remember the great flood, the fifteenth year of the Republic? |
| 乙：可不就是。水嘛，说来就来。 | B: That's how. Water doesn't knock. It just comes. |
| 乙：动锄头了？判了几年？ | B: Hoes? Did they do time for it? |
| 甲：提什么提。地里的活还没干完。 | A: Said what about them. The field isn't finished. |
| 乙：什么东西？ | B: What kind of something? |
| 甲：老辈子的事，谁还记得。 | A: Who still remembers those days? |
| 乙：判了三年，当场就判了。人证物证都在。 | B: Three years, sentenced on the spot. Witnesses and all the evidence. |
| 甲：邪门。 | A: Cursed. |
| 乙：邪门。 | B: Bad luck. |
| 乙：那就别挖了呗。 | B: Then just don't dig. |
| 甲：仁至义尽。陆家也认了。 | A: They did right by them. The Lus accepted. |
| 乙：也是。 | B: Yeah, fair enough. |

`a5_road` 的甲乙两句仍是**两个说话人各自的句子**（`Cursed.` / `Bad luck.`），没有合并成同一句。改的是文案，已录的配音按旧文本念 —— 重配与否由 lead 决定。

## 8 已知缺口（需要 lead 拍板）

1. **证物卡的文案仍是中文。** `《水簿》`、`《周有田往来账》`、`磨坊 · %d`、`学校 · %d` 这几张卡由 `scripts/evidence_archive.gd` 绘制，文案常量在 `scripts/diary_texts.gd` 的 `zhou_evidence()/mill_evidence()/mill_fake_evidence()`。**不在任务书给的六个文件里**，我没动。要做的话：在 `evidence_archive.gd` 绘制处包 `l10n_t`，再往表里补 4~6 条，约十几分钟。
2. **`_mdtest/ending_wire_check.gd` 在 HEAD 上本来就是红的**（`fails=2`）：a5_2026 的书热点在 `3f1d864` 换成了「校史室 · 旧账册」（diary=`zhou_ledger`），该套件仍按旧口径找 a5 的「水簿」。我在 HEAD `bca1423` 的干净 worktree 里复跑 `ending_wire_check.gd`，同样是 `ENDING_WIRE_CHECK_DONE fails=2` ⇒ 与本任务无关。门禁 L5 把这两条**钉成基线**（`L5_KNOWN_FAILS`），多红一条立刻变红；要清掉得改那个套件的 a5 条目，那不属于我的文件范围。
3. **`title_check.gd` 我改了**：原断言「标题页一共只有 2 个按钮」与语言按钮直接冲突。改成 3 个按钮，并补了语言按钮的文案 / 位置（夹在新游戏和退出之间）/ 可点性，以及 ↑↓ 焦点走 Start → Language → Quit 的顺序。改后 `TITLE_CHECK_DONE fails=0`。
4. 门禁 L5 需要先跑 `lab\\_l5.cmd` 生成 `lab\\_l10n_l5.txt`；该文件是产物，不随提交入库（缺文件时 L5a 会红，这是有意的）。
"""

body = doc.replace("@@GATE@@", "\n".join(gate_lines)).replace("@@SUITES@@", suite_tbl)
io.open("docs/FEEDBACK-l10n-text.md", "w", encoding="utf-8", newline="\n").write(body)
print("written", len(body), "chars")
