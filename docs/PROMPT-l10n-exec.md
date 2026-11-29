# L10n 英文化任务书（2026-11-29，lead 签发）

## 0 背景

游戏要投 itch（Game Off），需要英文文本 + 英文语音。lead 已完成本地化**骨架**：

- `scripts/l10n.gd`（autoload 名 `L10n`）：`lang`（"zh"/"en"，存 `user://settings.cfg`）、
  `t(zh)`（单条）、`t_block(zh)`（按行）、`set_lang()/toggle()`。
- `scripts/l10n_en.gd`：`const EN := { "中文原文": "English", ... }`。**key 是中文原文整串**，
  查不到自动回退中文。
- 已接线：`scripts/hud.gd:92-93`（检视框 title/text）、`scripts/hearsay.gd:304`（旁听台词逐行）、
  标题页与旁听提示条部分文案。
- **不在**本项目做：Godot `.translation`/`tr()` 体系、数据层双份文本（数据永远只有中文一份）。

## 1 子任务 A：`en-text`（文案 + 接线 + 门禁）

### 1.1 要翻的东西（全部落到 `scripts/l10n_en.gd` 的 `EN`）

| 来源 | 条数 | 怎么取 |
|---|---|---|
| `data/frames.json` 的 `hotspots[].title` / `.text`（含家具线索自动生成的） | 25 检视点 + 家具线索约 30 | 运行时由 `HouseShape.hotspots()` 拼出，**翻译时以 `scripts/house_shape.gd:54-126 const CLUE_TEXTS` 的 value 与 `frames.json` 的 hotspot 文案为准** |
| `scripts/diary_texts.gd` 的 `FAKE_MILL` / `RAW_MILL` / `ZHOU_EARLY` / `ZHOU_LEDGER` 等 | 4 段长文 | **按行翻**（`t_block` 逐行查表），行内 `{{原字|改去|另写}}` 标记原样保留英文对应位置 |
| `scripts/ending_report.gd` / `ending_form.gd` / `ending_outro.gd` 里的 57 个文案常量 | 57 | 逐条翻译并**在渲染处包 `L10n.t()`** |
| `scripts/diary_view.gd` 的 `HINT` 等界面提示 | ~6 | 同上 |
| `scripts/title_screen.gd` 的标题/副标题/按钮（部分已翻） | ~5 | 同上 |
| `scripts/hud.gd` 的操作提示、空间轴提示等 | ~8 | 同上 |

**风格要求**：克制、干燥、少形容词；人名用拼音（陆万山 Lu Wanshan、沈万山 Shen Wanshan、
沈德昌 Shen Dechang、沈建国 Shen Jianguo、沈明远 Shen Mingyuan、周有田 Zhou Youtian）；
年代用 `1926` 这种数字，不用 "the fifteenth year of the Republic"（除旁听台词里已有的口语说法）。
不要意译成华丽散文——原文是账本语气。

### 1.2 接线落点（只改这些文件）

- `scripts/diary_view.gd`：`show_pair()` 里对 `fake_raw`/`raw_raw` 用 `L10n.t_block()`，
  对 `left_title`/`right_title` 用 `L10n.t()`；`HINT` 常量改为渲染时 `L10n.t(HINT)`。
- `scripts/ending_report.gd` / `ending_form.gd` / `ending_outro.gd`：**所有 `draw_string` 的文案参数**
  与 Label 赋值处包 `L10n.t()`（多行的用 `t_block`）。**不要改任何布局常量与坐标**。
- `scripts/title_screen.gd`：`hint_label` 等已接；补「语言」按钮（见 1.3）。
- `scripts/hud.gd`：操作提示/空间轴文案包 `L10n.t()`。

### 1.3 语言开关（在标题页，不进游戏内）

`scripts/title_screen.gd` 里**用代码创建**一个按钮（不要改 `.tscn`），加到 `$Stack/Menu` 里
「开始新游戏」之后、「退出」之前，文案 `Language · 中文/English`，按一下 `L10n.toggle()`
并就地刷新本页所有文案（`hint_label`、三个按钮文字、副标题），并且**必须同时刷新年份刻度以外的所有文字**。
按钮 `focus_mode` 保持默认（要能用方向键选），但**注意** `disabled=true` 的按钮在 Godot 4.7 仍会被
方向键选中（见 `docs/_archive/2026-11/decisions/`），别用 disabled。

### 1.4 门禁（新建 `_mdtest/l10n_check.gd`）

`L10n.lang = "en"` 之后断言：

- **L1** 25 个检视点的 `title`/`text`、6 个 zone 的 24 句台词、3 本书的全部行、57 个结局常量，
  逐个过 `L10n.t()`/`t_block()` 后**不含任何 CJK 字符**（`0x4E00-0x9FFF`）。**这是最重要的一条**，
  缺翻译会直接被抓出来。
- **L2** `EN` 表里没有空 value、没有重复 key、value 里没有残留中文标点 `。，、「」`。
- **L3** `L10n.set_lang("en")` 后写 `user://settings.cfg`，重新 `load_settings()` 仍是 `en`。
- **L4** 切回 `"zh"` 后所有文案与原文逐字相同（回退无损）。
- **L5** 跑 `greybox/diary/hearsay/ending_wire/npc/sort/asset_draw/scene_bake` 全绿，基线数字不变
  （`standable=9665`、`to_a5=8177`、`blocked_at_step=[145,155,793,395]`）。

## 2 子任务 B：`en-voice`（英文配音）

- 台词表：`lab/_voice_en_lines.json`（24 条，字段 `scene/i/zh/en/voice`，voice ∈ {英文女生, 英文男声}）。
- 生成：`node D:\Documents\deepseek-harness\default-workspace\qwen-media.mjs tts "<en>" --voice <voice> --out <tmp>`
- 后处理：ffmpeg（`C:\Users\lyh\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.2-full_build\bin\ffmpeg.exe`）
  转 **22050Hz 单声道 16bit PCM** → 掐首尾静音 `-45dB/20ms` → 起音 10ms 淡入 → 峰值归一 0.85。
- 落地：`assets/audio/voice/en/<scene>_<i>.wav` + `.wav.import`（`compress/mode=0`）。
- `scripts/audio.gd`：`play_voice()` 按 `L10n.lang` 选 `voice/` 或 `voice/en/`；峰值表补英文那 24 条
  （`VOICE_PEAKS` 同款做法）；`voice_ready_check()` 的条数门槛保持"至少 24 条可用"。
- 门禁：`_mdtest/l10n_voice_check.gd` 断言英文 24 条全在、采样率/位深/峰值达标、`lang=en` 时
  `play_voice` 取到的是 `en/` 路径（打印实际路径）。

## 3 纪律

- **不许 push**；提交前问 lead。只 `git add` 自己白名单里的文件，禁止 `git add -A`。
- 不许改 `data/frames.json` 的形状/hotspot 坐标、不许改地图几何、不许重烘（除了本任务必须的）。
- 本机跑 Godot 只能 `lab\_run.cmd <out> <args>`（headless）或 `lab\_shot.cmd <out> <args>`（窗口）；
  `cmd /c "\"<godot>\" ... > out"` **不真跑**。
- `%APPDATA%` 对 Godot 只读 ⇒ 跑 `user://` 相关检查前 `$env:APPDATA="$PWD\lab\_userdata"`。
- 交付：`docs/FEEDBACK-l10n-text.md` / `docs/FEEDBACK-l10n-voice.md`，逐条列门禁输出数字。