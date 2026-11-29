# 标题页重做 + 设置浮层 / 语言切换（2026-11-29）

对应反馈：

- 「进入游戏前的预览设置模块需要调整，这点需要放在设置里，设置里需要出现"语言：简体中文"这一条，然后点击中文后，下拉菜单，切换 English，显示改成"Language：English"」
- 「主界面应该还是之前草稿时候的状态，需要重新做一遍美术」

## 1. 标题页做了什么

| 项 | 做法 |
| --- | --- |
| 背景 | `assets/art/cover_plain_1260x1000.png`（无字版封面）铺满 1280×720，`stretch_mode = KEEP_ASPECT_COVERED`（等比放大到盖满，左右各裁掉一点，**不留黑边**） |
| 压暗 | 两道 `GradientTexture2D`：顶部 330px 黑→透明（天太空、字太白时兜底），底部 420px 透明→黑 0.9（托住按钮和提示行） |
| 标题 | `SHIFT` 92px + 字距 14（`FontVariation.spacing_glyph`）+ 8px 深色描边；中文名 `阈限迁移` 36px（英文态 26px，因为 `LIMINAL SHIFT` 更长）；副标题一句话 |
| 安全区 | 标题块 y=38→229（屏幕上 45% 之上），按钮块 y=440→624，两者不重叠，底部给提示行留出位置 |
| 字体 | 全部走项目主题字体 `assets/fonts/NotoSansSC-400.tres`（同源的 `NotoSansSC-VF.ttf`），没有引入任何新字体 |

按钮：`开始游戏` / `设置` / `退出`，340×54 竖排居中，`↑`/`↓` 在三个之间循环，`Enter` 确认，鼠标同样可点。
`退出` 在 Web 构建里隐藏（`OS.has_feature("web")`）。

## 2. 设置浮层

同一个 `scenes/title.tscn` 里的 `SettingsLayer`（默认 `visible = false`），不新开场景。

```
设置
──────────────────────────
语言：简体中文 ▼      ← 点开
  简体中文            ← 当前项
  English
↑ ↓ 选择 · Enter 确认 · Esc 返回
                        [返回]
```

- 点语言行 → 下拉展开，焦点落在**当前语言项**上（不是永远落第一项）。
- 选任一项 → 立刻 `L10n.set_lang()`、整页文案即时刷新、下拉自动收、焦点回到语言行。
- `Esc`：下拉开着时只收下拉，再按一次才关浮层（不让一次 Esc 把两层一起关掉）。
- 浮层打开时三个入口按钮 `focus_mode = FOCUS_NONE`，关闭后恢复 `FOCUS_ALL`。这条是必须的：Godot 4.7 里方向键的焦点搜索**不看 `disabled`**，只被 `focus_mode` 挡住，光靠 `disabled = true` 仍然会把焦点偷到背后的按钮上。
- 切换写入 `user://settings.cfg`（`[ui] lang=zh|en`），重启后保持。

## 3. 两个文案上的决定

1. **语言行用 `▼`（U+25BC），不是设计稿上的 `▾`（U+25BE）。**
   实测项目字体 `NotoSansSC-VF.ttf` **没有 U+25BE 这个字形**（`has_char(0x25BE) == false`），
   写了会直接画成豆腐块。`▼` 有字形，所以统一用 `▼`。门禁里把这条钉死了：
   `has_char(0x25BC) == true` 且 `has_char(0x25BE) == false`，将来谁换字体这条会立刻报。
2. **英文值里不许有中文标点。** 中文原文是 `语言：简体中文 ▼`（全角冒号），英文值是
   `Language: English ▼`（半角冒号 + 空格）。词条表的键永远是中文原文，值才是英文。

`scripts/l10n_en.gd` 里为标题页新增/改写的键（键=中文原文）：

```
"SHIFT · 阈限迁移" → "SHIFT"
"阈限迁移"          → "LIMINAL SHIFT"
"开始游戏"          → "Start Game"
"设置"              → "Settings"      （入口按钮和浮层标题共用）
"退出"              → "Quit"
"语言：简体中文 ▼"   → "Language: English ▼"
"简体中文"          → "Simplified Chinese"
"↑ ↓ 选择 · Enter 确认 · Esc 返回" → "↑ ↓ select · Enter confirm · Esc back"
"返回"              → "Back"
```

旧的 `"SHIFT · 换班"`、`"开始新游戏"`、`"Language · 中文 / English"`、`"中文"` 四条已删（没有任何界面再引用）。

## 4. 门禁原始输出

### `_mdtest/title_check.gd`

```
TITLE_CHECK_DONE fails=0
```

关键行（完整日志见 `lab/_title_run.txt`）：

```
  ALL_BUTTONS=7 ["开始游戏", "设置", "退出", "语言：简体中文 ▼", "简体中文", "English", "返回"]
PASS T1a 不存在名为「继续」的按钮（实测 0 个）
PASS T1a 背景等比铺满（STRETCH_KEEP_ASPECT_COVERED，实测 6）
PASS T1c 标题变体与主题字体同源（同一个 FontFile，实测 res://assets/fonts/NotoSansSC-VF.ttf / res://assets/fonts/NotoSansSC-VF.ttf）
PASS T1c 字体确实没有 U+25BE ▾（所以语言行故意用 ▼）
PASS T1e 标题块在中上部安全区（38.0 → 229.0，上限 324.0）
PASS T1e 按钮块落在下半屏且不顶到提示行（cy=532.0，底边=624.0 < 660.0）
PASS T1f 浮层打开时三个入口 focus_mode=NONE（实测 0/0/0）
PASS T1f 语言行 = Language: English ▼（实测 Language: English ▼）
  T1G_ROUNDS=["en/disk=en", "zh/disk=zh", "en/disk=en", "zh/disk=zh", "en/disk=en", "zh/disk=zh"]
PASS T1g 往返 3 次共 6 次切换（实测 6 次）
PASS T2 「开始游戏」真的进了主场景（res://scenes/main.tscn）
TITLE_CHECK_DONE fails=0
```

新增的 T1g 就是反馈里要求的「往返 3 次、`L10n.lang` 与落盘值一致」：每轮用**真按钮**点一遍，
切完立刻读 `user://settings.cfg` 的 `ui/lang`，和 `l10n_is_en()` / autoload `L10n.lang` 三方比对，6 次全一致。

### `_mdtest/l10n_check.gd`

```
L10N_CHECK cases=213
PASS L1a 英文模式：251 条文案无 CJK / 无空值
PASS L2a 词条 242 条，无空值
PASS L2c 英文值里无中文标点
PASS L3c load() 之后是 en（重启记得住）
PASS L4 切回 zh：213 条文案逐字还原（0 条不一致）
PASS L5a 八套回归都跑到了（缺 0 套）
PASS L5b 回归与基线一致（新红 0 条）
PASS L5c 几何基线 standable=9665 未变
PASS L5d 几何基线 to_a5=8177 未变
PASS L5e 几何基线 blocked_at_step=[145,155,793,395] 未变
L10N_CHECK_DONE fails=0
```

> L5 基线改动说明：`ending_wire_check` 曾有两条既有红（`a5_2026` 书热点还按旧口径找「水簿」），
> 之前的基线钉的是 `fails=2`。现在这两条已经修好、日志里是 PASS，所以把基线**收紧到 0**
> （`L5_KNOWN_FAILS := {}`、`L5_KNOWN_FAIL_PREFIX := []`）。以后再冒出一条 FAIL 就是新红，
> 不是放宽。

### 八套回归（`lab\_l5.cmd`，八次 `EXIT_0`）

```
[greybox_check]      REACH_OK=true          EXIT_greybox_check=0
[diary_check]        DIARY_CHECK_DONE fails=0
[hearsay_check]      HEARSAY_CHECK_DONE fails=0 warns=0
[ending_wire_check]  ENDING_WIRE_CHECK_DONE fails=0
[npc_check]          NPC_CHECK_DONE fails=0
[sort_check]         SORT_CHECK_DONE fails=0
[asset_draw_check]   ASSET_DRAW_CHECK_DONE fails=0
[scene_bake_check]   SCENE_BAKE_CHECK_DONE fails=0 checks=3064
```

`phasing_check` 单独跑：

```
PHASING_CHECK_DONE fails=0 warns=0
PAIR_0_1_BLOCKED=103 / PAIR_1_2_BLOCKED=95 / PAIR_2_3_BLOCKED=581 / PAIR_3_4_BLOCKED=295
PAIR_A4_A5_NEAR0=true
```

## 5. 实机截图（1280×720，窗口模式，OpenGL 3.3 / RTX 5060）

- `lab/_shots/title_new_zh.png` — 中文标题页
- `lab/_shots/title_new_en.png` — 切到英文后的设置浮层
- `lab/_shots/title_new_en_dropdown.png` — 下拉展开（`Simplified Chinese` / `English`）

日志：`SHOT title_new_zh (1280, 720) ... (err=0)` 等三行 + `TITLE_SHOT_DONE`（`lab/_title_shot.txt`）。

## 6. 我自己觉得最丑的三处

1. **副标题压在树干和人身上。** `五个年份，一条时间轴，一桩埋了百年的案子。` 正好横穿老槐的亮树皮纹理，
   右半句「案子。」后面是最亮的一段，靠 6px 描边（alpha 0.62）硬扛才勉强可读。根治要给它加局部压暗条，
   但那样会在插画正中切出一道明显的黑带，取舍之下选了描边。
2. **设置面板像「工程师做的 UI」。** 640×400 的实心深板 + 1px 暖金描边，和封面那种手绘氛围是两套语言。
   更明显的是：下拉展开时为了不让面板跳尺寸，用 `Filler` 预留了空间，于是语言项以下会空出一大块，
   看着像没排完版。
3. **三颗按钮没有主次，还正好盖住人物和灯笼。** `开始游戏` 和 `退出` 长得一模一样（同 340×54 同色），
   整列又压在画面视觉中心上，把提灯的人和那盏灯挡掉大半。低成本改法是宽度收到 300、底色 alpha 再降一档。
   另外按钮只有 hover/pressed 变暗这一档反馈，没接 `Aud` 做音效，手感偏干。

## 7. 改动的文件

```
scenes/title.tscn              重写（新布局 + 设置浮层）
scripts/title_screen.gd        重写（三入口 + 浮层逻辑 + 语言刷新）
scripts/l10n_en.gd            标题页词条（新增 8 条、删 4 条旧键）
_mdtest/title_check.gd         重写（新布局断言 + T1g 落盘往返）
_mdtest/l10n_check.gd          _cases_ui 跟上新常量；L5 基线收紧到 0
docs/FEEDBACK-title-settings.md 本文件
```

`assets/art/**` 只读引用，未改动；`project.godot`、`scripts/world_view.gd`、`scripts/timeline.gd`、
`scripts/asset_draw.gd`、`data/**`、`assets/village/**` 一律未碰。