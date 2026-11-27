# F1 · 开始界面 + 存档初始化（执行反馈）

> 执行：子代理 f1-title，2026-11-27。任务书 `docs/PROMPT-fixbatch1-exec.md` §通用铁律 + §F1。
> 父提交 `e2ff7f0`（`fix(hearsay): 继续提示只在最后一行画(F4b)`）。本文件与代码同一笔提交，只 add 白名单 5 个文件，未 push。
> **F1b 修订（同日）**：lead 复验后要求去掉「继续」入口 —— 见 §3「为什么最后没有『继续』」。本次改动仍只用白名单 5 个文件。

---

## 1. 改了什么（全部落在白名单内）

| 文件 | 规模 | 说明 |
|---|---|---|
| `scenes/title.tscn` | 新建 | 根 `Title`(Control, 全屏) + `Stack`(VBoxContainer, 垂直居中) 内的 `TitleLabel`/`SubtitleLabel`/`Gap`/`Menu`(两个 Button)/`HintLabel` |
| `scripts/title_screen.gd` | 新建 | 标题界面逻辑 + `_draw()` 手画背景（24 段纵向渐变 + 年份轴 5 刻度） |
| `project.godot` | **+1 / −1** | 只有 `run/main_scene`：`res://scenes/main.tscn` → `res://scenes/title.tscn` |
| `_mdtest/title_check.gd` | 新建 | 门禁 T1/T2/T3/T5，`--shots` 时截图 |
| `docs/FEEDBACK-fixbatch1-F1.md` | 新建 | 本文件 |

`git status --short` 核对：白名单外只有别人既有的 WIP（`README.md`、`data/frames.json`、`scripts/main.gd`、`scripts/audio.gd`、`scripts/diary_*.gd`、`_ref/art/**` 等），我一个字节没碰。

### 实现要点

- **入口只有两个**：`开始新游戏` / `退出`（`OS.has_feature("web")` 时隐藏，Web 上就剩一个）。文案 `SHIFT · 换班`，副标题「五个年份，一条时间轴，一桩埋了百年的案子。」，提示「↑ ↓ 选择 · Enter 确认 · 鼠标点击也可以」。
- **布局**：所有内容装在一个拉满全屏的 `Stack`(VBoxContainer, `alignment=ALIGNMENT_CENTER`) 里 ⇒ 标题/副标题/提示水平居中、整块垂直居中（实测内容中线 cy=360.0 对上屏幕中线，底边 533.0，离年份轴 648 还有 115px）；按钮块 `size_flags_horizontal=SIZE_SHRINK_CENTER` 居中，按钮内文字也居中。
- **开始新游戏**＝硬清档：`EvidenceStore.clear()` → 删 `EvidenceStore.SAVE_CANDIDATES` → `EndingStore.reset()` → 删 `EndingStore.SAVE_CANDIDATES` → `change_scene_to_file("res://scenes/main.tscn")`。删文件用 `DirAccess.remove_absolute`，不存在不算错。
- **字体**：不另设，用 ProjectSettings 的 `gui/theme/custom_font`（`assets/fonts/NotoSansSC-400.tres`）。T1c 逐字验字形，采样串**从节点实际文案拼出来**再补 `_draw()` 手画的「时间轴」+ 五个年份 + `↑↓·`，共 95 字 **0 缺**；底层 `FontFile.allow_system_fallback=false`（系统字体补不了 ⇒ Web 上也不会假绿）。
- **背景**：不引任何外部图片，`_draw()` 里画 24 段纵向渐变（`#0F1419`→`#26241F`）+ 一条年份轴 + 五根刻度（1926/1951/1976/2001/2026），刻度高度 18+8·i，越往后越高。**刻度等距、不按年份线性缩放**——这是「五个时代」的隐喻，不是比例尺。

---

## 2. 门禁实测数字（F1b 后重跑）

### T1 `title_check` —— PASS（`TITLE_CHECK_DONE fails=0`）

- headless：**30 PASS / 0 FAIL**，退出码 0。
- 窗口模式（`-- --shots`）：**33 PASS / 0 FAIL**（多出 T5 的 3 条），退出码 0。

关键行：

```
run/main_scene=res://scenes/title.tscn
ALL_BUTTONS=["开始新游戏", "退出"]
T1a 不存在名为「继续」的按钮（实测 0 个） / 标题页一共只有 2 个按钮（实测 2 个）
TITLE_CJK_SAMPLED=95 MISSING=0
T1c 标题字体 = res://assets/fonts/NotoSansSC-400.tres（底层 FontFile 关着系统兜底）
T1e 标题 cx=640.0 / 副标题 cx=640.0 / 按钮块 cx=640.0（屏幕中线 640）
T1e 内容 cy=360.0（屏幕中线 360）/ 底边 533.0（年份轴在 648）
T1d grab_focus→Start，↓→Quit，↑→Start
```

### T2 新游戏后存档为空 —— PASS

```
PRE_NEW_GAME  save=true load=true count=2 file_exists=true      ← 前置：真造了 2 张证物卡
POST_NEW_GAME file_exists=false count=0 observations=0
T2 新游戏后 user://evidence_archive.json 不存在
T2 新游戏后 EvidenceStore.count()==0
T2 新游戏后观察记录 0 条
T2 新游戏后 user://ending_form.json 不存在
```

（「开始新游戏」真的把场景换成了 `Main`，断言用的是 `current_scene.name == "Main"`，不是只看按钮回执。）

### T3 `project.godot` diff 只有一行 —— PASS

```
$ git diff --numstat project.godot
1       1       project.godot

-run/main_scene="res://scenes/main.tscn"
+run/main_scene="res://scenes/title.tscn"
```

### T4 六套回归 + greybox 基线 —— 全绿、逐位不变

输出：`lab/_out_f1_<套件>.txt`（本轮新跑，非旧文件）。

| 套件 | 结果 |
|---|---|
| `greybox_check` | `WORLD_OK=true START_OK=true HOTSPOTS_OK=true REACH_OK=true`，EXIT=0 |
| `sort_check` | `SORT_CHECK_DONE fails=0` |
| `npc_check` | `NPC_CHECK_DONE fails=0` |
| `asset_draw_check` | `ASSET_DRAW_CHECK_DONE fails=0` |
| `phasing_check` | `PHASING_CHECK_DONE fails=0 warns=0` |
| `scene_bake_check` | `SCENE_BAKE_CHECK_DONE fails=0 checks=3048` |

greybox 基线（期望＝任务书 §通用铁律 6，全部一致）：

```
solids          = 238 / 299 / 379 / 649 / 834        FRAME[0..4]
hotspots        = 10 / 11 / 13 / 12 / 8              FRAME[0..4]
standable       = 15101
to_a5           = 13613
blocked_at_step = [145, 155, 793, 395]
band_total      = 288   （band_full=288, band_ratio=100%）
SPACE_MOVE_DX   = 40.0
WALL_STOP_Y     = 880.0
UNEXPLAINED_BLOCKS = 0
```

另外跑了一次真启动冒烟：`--headless --path . --quit-after 90` → EXIT=0，日志里除沙箱噪声 `Failed to read the root certificate store` 外无 ERROR（即 `run/main_scene` 指向标题场景后项目能正常起）。

F1b（删「继续」+ 改居中布局）之后又单独复跑了 `greybox_check`（`lab/_out_f1b_greybox.txt`）：`WORLD_OK/START_OK/HOTSPOTS_OK/REACH_OK=true`，上面那组数字**逐位不变**（标题场景不碰世界，理应如此）。

### T5 截图 —— PASS

`lab/_shots/title.png`（1280×720，窗口模式跑出来的）。

```
PASS T5 截图尺寸 (1280, 720)（逻辑 1280×720）
  T5 标题区 [P: (0,187), S: (1280,87)]：亮像素 6543 / 总亮像素 7252
PASS T5 标题区有实际笔画（亮像素 6543 > 2000）
  T5 标题区平均色 r=0.14 g=0.15 b=0.15
PASS T5 标题区不是全黑（r=0.14）
```

人眼复核过截图：`SHIFT · 换班`、副标题、两个按钮、「时间轴」+ 五个年份刻度**全部是正常字形，无豆腐块**；截图取的是**首次启动**瞬间，焦点框在「开始新游戏」上，页面里没有「继续」。

---

## 3. 为什么最后没有「继续」（F1 本来做了，F1b 又删了）

`scripts/evidence_store.gd` 存的是**证物库 + 归档表**，不是关卡进度；游戏本体是「五个年份一条时间轴，从头走到尾」。所以：

- 存档里**没有可重放的进度点**：时间轴永远从 A1 开始。「继续」进去还是从头开始。
- 而「继续」会带着**上一局的证物 / 归档表**进新一局 —— 也就是说，一个叫「继续」的按钮，行为上既不是「接着上次」也不是「新的一局」。名字和行为对不上，比根本没有这个按钮更糟。
- 所以 F1b 直接**不提供**这个入口：标题页只有 `开始新游戏`（硬清档）和 `退出`。`evidence_archive.json` / `ending_form.json` 只在新游戏入口被删掉。
- 真要做「读档续玩」，得先在 `main.gd` 里加一层 `entry_frame` 恢复层（把「从哪一帧开始、玩家站在哪、哪些证物已收」一起存进去）。那是另一条线的事，`main.gd` 也不在我白名单里。

（F1 第一版做过「无存档置灰」的「继续」，lead 复验时按上面的理由否掉了；门禁里对应的断言已改成「整棵树里不存在名为『继续』的按钮」。）

---

## 4. 我发现的真问题（要 lead / 后续批次定）

1. **结局走完没有回标题的路**（任务书 §F1.5 已知，我只是确认）：`scripts/ending_outro.gd` 落定后直接停在那，玩家只能关窗口。建议由 `main.gd`（不在我白名单）在 `ending_outro` 的 `_finish()` 回调后提供一个「回到标题」按钮，调 `change_scene_to_file("res://scenes/title.tscn")`。**我没动任何结局脚本**。
2. **Godot 4.7 里 disabled 的 Button 仍然会被焦点导航选中**（F1 第一版实测，虽然「继续」后来删了，这条对以后任何置灰入口都成立）：
   `btn.disabled = true` 之后从上一个入口按 ↓，焦点**照样落到置灰项**上，键盘用户会卡在一个按下去没反应的项上。
   修法是**同时**把 `focus_mode` 收掉：`btn.focus_mode = Control.FOCUS_ALL if 可用 else Control.FOCUS_NONE`。
   ⇒ 后续任何线做「置灰入口」都要这么写，光 `disabled` 不够。
3. **本沙箱 `%APPDATA%` 对 Godot 进程只读**：`user://` 写不进去（`FileAccess.open(user://..., WRITE)` 返 null、`user://logs` 打不开）。不重定向时 T2 会**假绿**（存档压根没写成功，「新游戏后不存在」自然成立）。
   跑法必须是：`$env:APPDATA="$PWD\lab\_userdata"` 再调 godot，`OS.get_user_data_dir()` 落到 `lab/_userdata/Godot/app_userdata/shift`，`user://` 才真可写。`title_check` 里已经把实际 `USER_DATA_DIR` 打出来了，供核对。
4. **并发改文件的假红**：19:51 那次窗口跑出现过一次
   `ERROR: Failed to load script "res://scripts/main.gd" with error "Parse error".`
   当时 `scripts/main.gd` 正被别的线改写（时间戳 19:51:50）。19:53 复跑干净、`fails=0`。
   顺带记录：`--check-only -s res://scripts/main.gd` 报 `Identifier not found: Aud` 是 **-s 模式下 autoload 全局名未注册**造成的假警报（`ending_outro.gd` 的注释里有同样说明），不是真解析错误——别拿它判红。
5. **`.uid` 没入库**：Godot 4.7 为新脚本生成了 `scripts/title_screen.gd.uid`、`_mdtest/title_check.gd.uid`，**白名单里没有 `.uid`，我没 add**（HEAD 里其实有 44 个历史 `.uid` 是入库的，本批其他线也一律留成未跟踪）。要统一的话建议 lead 单独一笔 `git add '**/*.uid'`，别混进功能提交。

---

## 5. 复跑命令（本机唯一可用姿势）

```powershell
cd 'D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift'
$env:APPDATA = "$PWD\lab\_userdata"      # ← 不加这行 user:// 只读，T2 假绿
$g = 'D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe'

# T1/T2（无窗口）
cmd /c "`"$g`" --headless --path . -s res://_mdtest/title_check.gd > lab\_out_title.txt 2>&1"

# T5（要窗口，游戏窗口会自己出现再退出）
cmd /c "`"$g`" --path . -s res://_mdtest/title_check.gd -- --shots > lab\_out_title_shots.txt 2>&1"
```

`title_check` 跑完会把自己造的存档全部删掉（`SAVE_CLEANUP`），不会留垃圾。