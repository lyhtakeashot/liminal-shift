# 修复批次 1（F1–F4）执行任务书

> 签发：lead，2026-11-27 19:50。HEAD `9170088`。**全部只在本地提交，禁止 push。**
> 本批 4 条互不重叠（文件白名单严格分开），可以并行。
> 用户原话（m03403）作为验收口径，逐条对应到 §F1–§F4。

## 通用铁律（每条都适用）

1. **只改白名单里的文件**。改完 `git status --short` 自己核对一遍，白名单外出现你的改动就是失败。
2. **`git add` 只加自己改的文件**，不许 `git add -A`、不许 `git commit -a`、不许动别人的 WIP（工作区有 700+ 行历史未提交内容，不是你的）。
3. Godot 跑法（本机唯一可用姿势）：
   `cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/<name>.gd > lab\_out_<name>.txt 2>&1"`
   再 `Get-Content`。**不要用 PowerShell 的 `&`/`Start-Process`**（报 Access is denied）。
   需要窗口的（截图）去掉 `--headless`。
4. **改了 `assets/**` 必须显式重导**：`--headless --path . --import`，否则探针读到的是 `.godot/imported` 旧缓存（上一个子代理被这个坑过，E9 假绿）。
5. `Get-Content | ConvertFrom-Json` 读 `data/frames.json` 会因 GBK 解码炸，用 Python 或 `read`/`grep` 工具。
6. 回归基线（**任何一条变动就是回归**）：
   `solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、`standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`band_total=288`、`SPACE_MOVE_DX=40`、`WALL_STOP_Y=880`、`UNEXPLAINED_BLOCKS=0`。
7. 交付写 `docs/FEEDBACK-fixbatch1-<编号>.md`：改了什么、门禁数字、你做不到的、你发现的真问题。

---

## F1 · 开始界面 + 存档初始化

**为什么**：用户 m03403 第 6、7 条——「游戏的初始化没做，进入游戏都能保存进度」「开始游戏的界面没做」。
现在 `run/main_scene` 直接是 `res://scenes/main.tscn`，一开就进游戏；`user://evidence_archive.json`、`user://ending_form.json` 却持久化，上一局的证物/归档表会带进下一局。

**要做**
1. 新建 `scenes/title.tscn` + `scripts/title_screen.gd`，做成 `run/main_scene`。
2. 标题界面（用现有中文字体，不许出现硬件字体/豆腐块）：
   - 游戏名 `SHIFT · 换班`（副标题可用一句时间轴梗，别超过一行）
   - 三个入口：`开始新游戏`、`继续`（无存档时置灰）、`退出`（Web 下隐藏）
   - 键盘可操作（上下选、回车确认、Esc 无操作）；鼠标点击也要能用
   - 一张背景：可以就画一张渐变 + 五个年份的刻度线，**不要**引外部图片
3. `开始新游戏`：调 `EvidenceStore.clear()` + 清 `user://ending_form.json`（`EndingStore` 若有 clear 就调，没有就删文件）→ `get_tree().change_scene_to_file("res://scenes/main.tscn")`。
4. `继续`：只检查存档文件存在与否决定是否置灰；**不做**「接着上次进度」的重放（时间轴是从头走的，见 feedback 里写清楚这个取舍）。
5. 游戏内回到标题：`Esc` 目前有别的用途，**不要抢**。只做一件事——结局走完之后加一个「回到标题」入口（结局相关脚本不在你白名单里，就在 feedback 里写清建议，别改）。

**白名单**：`scenes/title.tscn`(新)、`scripts/title_screen.gd`(新)、`project.godot`（只改 `run/main_scene` 一行）、`_mdtest/title_check.gd`(新)、`docs/FEEDBACK-fixbatch1-F1.md`(新)。

**门禁 F1**
- T1 `title_check`：标题场景能 load、三个入口节点存在、无存档时「继续」disabled、有存档时 enabled（自己造一个空文件再删掉）。
- T2 起一个新游戏后 `user://evidence_archive.json` 不存在或 count()==0。
- T3 `project.godot` 的 diff 只有 `run/main_scene` 一行。
- T4 六套回归 + greybox 基线逐位不变（标题场景不影响世界，理应全绿）。
- T5 截图 `lab/_shots/title.png`（窗口模式），中文不豆腐。

---

## F2 · 真假《水簿》分时期

**为什么**：用户 m03403 第 5 条——「真假水簿的检视需要调整，现在不管在那个时期都能看到两本」。
现状：`scripts/diary_view.gd:63` 恒调 `DiaryTexts.mill_pair()` 并排显示两本；`scripts/main.gd:169` 只认 `"diary": "mill"`。

**要做**
1. `data/frames.json`：把三帧的 `"diary": "mill"` 按剧情改成带可见范围的值。**只允许改这个键的值**，其余字节一个都不许动（用 Python 读改写，写完再 dump 一次确认其他叶子没变）。
   - 建议值域：`"mill_fake"`（只翻到假本）、`"mill"`（两本对照）。
   - 哪一帧给哪个值 **由你从 `docs/story.md` / `docs/npc.md` 里读剧情决定**，并在 feedback 里写理由（一句话一帧）。找不到依据就停下来写「需要 lead 裁定」，别猜。
2. `scripts/diary_texts.gd`：加 `static func mill_fake_only() -> Dictionary`（左侧假本 + 右侧空白/「原稿缺损」提示，不要伪造真本内容）。
3. `scripts/diary_view.gd`：`show_pair()` 支持「单页模式」；单页时右侧画一页空白并写 `原稿缺损`，`turn()` 最多到 1 页。
4. `_try_open_diary()` 是 `scripts/main.gd` 里的（**不在白名单**）⇒ 你只能在 diary_view 里按 `archive_hook` 或注入的 book id 分流。若确实改不动，写进 feedback 请求 lead 单独派一条，别自己改 main.gd。
5. `collect_copy(year)` 只能收当前可见的那本；单页模式收假本。

**白名单**：`scripts/diary_view.gd`、`scripts/diary_texts.gd`、`data/frames.json`（只许改 `diary` 键的值）、`_mdtest/diary_check.gd`(新)、`docs/FEEDBACK-fixbatch1-F2.md`(新)。

**门禁 F2**
- D1 三帧分别打开，页数/标题符合你的设定；`diary_check` 断言：假本单页时 `page_count==1`、双本时 `page_count==2`。
- D2 `data/frames.json` 结构 diff：叶子变化只有 `diary` 那几条。
- D3 六套回归 + greybox 基线逐位不变（`hotspots` 那五位尤其不能变）。
- D4 两张截图：A1 账桌（单页）、A3 账桌（按你的设定）。

---

## F3 · 美术资产接线（只做低风险那部分）

**为什么**：用户 m03403 第 1 条——「美术资产还差很多，这点你安排了吗」。
现状（lead 已核实）：`assets/village/_classmate/` 已接 **168 个道具**；`美术资产/` 还有约 **150 个源文件没接线**——房屋图集、地皮 autotile、树。
**已实测的硬约束**：地皮/房屋图集 32px 对齐率只有 38%（`GK_A2_CCautotile_1.png`）/ 9%（`GK_A5_CCfloors_1.png`），主色偏蓝绿，与本项目 A4 土黄 `#8a7a5a`、A5 柏油 `#56564f` 不匹配 ⇒ **不许硬接图集**，接上去整屏花。

**要做（按优先级，做不完就停在哪条写清楚）**
1. **先出清单**：把 `美术资产/` 下每个文件按「能直接当贴图用 / 需要切图 / 风格不兼容」三档分类，写 `docs/ART-MAPPING-remain.md`（这张表本身就是交付物）。
2. 只接**单文件、尺寸规整、色调能看**的那些：树、石头、栅栏、草簇这类装饰物，接到 `scripts/asset_draw.gd` 的场景贴图表（现有 `SCENE_FILES` 的写法）。
3. 每接一批，出一张实机对比截图（同一位置接前/接后），放 feedback。
4. **绝对不要**：改 `data/frames.json`、改房屋 `house_shape.gd`、把图集整张塞进去、用 AI 重画。

**白名单**：`assets/village/**`、`scripts/asset_draw.gd`、`assets/village/*.import`、`docs/ART-MAPPING-remain.md`(新)、`docs/FEEDBACK-fixbatch1-F3.md`(新)、`_mdtest/asset_draw_check.gd`（**只许新增断言**，不许改既有断言）。

**门禁 F3**
- A1 `asset_draw_check fails=0`；`scene_bake_check fails=0 checks=3048`。
- A2 六套回归 + greybox 基线逐位不变。
- A3 每批接线的接前/接后截图各一张，路径写进 feedback。
- A4 清单表覆盖 `美术资产/` 全部文件（数量对得上，写清总数）。

---

## F4 · 配音句间停顿

**为什么**：用户 m03403 第 2 条——「配音比之前好，但是在一句话说完、打句号的地方没有停顿」。
现状：`scripts/hearsay.gd` 的 `WAIT(i)` 在语音结束当帧就推进下一行，四句话连成一串。

**要做**
1. `scripts/hearsay.gd`：语音结束后进 `WAIT`，**至少停顿 `LINE_GAP := 0.35` 秒**（可调常量，写注释说明它是什么）再自动进下一行；这句台词的最后一行不自动关，保持现在的「按空格/左键关」。
2. 空格/左键在 `WAIT` 期间按下仍然立刻推进（停顿不能拖慢想快进的玩家）。
3. 若一句配音**本身**在句号处该有停顿而文件里没有（TTS 合成问题），这是素材问题不是逻辑问题 ⇒ 在 feedback 里写出来，并用 `lab/_voice_post.py` 的方案说明可怎么补（**不许自己重跑 TTS**）。

**白名单**：`scripts/hearsay.gd`、`_mdtest/hearsay_check.gd`、`docs/FEEDBACK-fixbatch1-F4.md`(新)。**不许动 `scripts/main.gd`、`scripts/audio.gd`**（`audio.gd` 被 F5 脚步占用）。

**门禁 F4**
- V1 `hearsay_check fails=0`，且新增断言：相邻两行 `line_started` 的时间差 ≥ 上一行语音时长 + `LINE_GAP`（用现有的假探针注入即可）。
- V2 手动推进（advance）在 `WAIT` 期仍立刻生效，断言时间差 < 1 帧。
- V3 六套回归 + greybox 基线逐位不变。