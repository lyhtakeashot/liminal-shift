# 游戏内暂停 / 设置菜单（Esc）· 交付说明

日期：2026-12-01
需求原话：「改语言设置这点进了游戏之后应该也能改才对，在游戏里按 esc，应该能弹出一个设置界面，这点需要做一下」

## 做了什么

- 新增 `scripts/pause_menu.gd`（`extends Control`）：`open() / close() / is_open() / toggle()`，
  外加语言行专用的 `switch_lang()`。竖排四项 + 提示行，视觉照抄标题页的设置浮层
  （同样的 StyleBoxFlat 三档、同样的 accent `Color(0.74,0.65,0.44)`、同样的 18/8 内容边距）。
  - 「继续游戏」→ `close()`
  - 「语言：简体中文 ▼ / Language: English ▼」→ 点一下在中 / 英之间翻，立刻生效并落盘
  - 「返回标题」→ 先解冻再 `change_scene_to_file("res://scenes/title.tscn")`
  - 「退出游戏」→ `OS.has_feature("web")` 时整行隐藏（与标题页同口径）
- `scripts/main.gd`（+59 / −3 行）：
  - 菜单挂在 Main 下、建在最后 → 画在最上层（不改 `scenes/main.tscn`）；
  - `_process` 里轮询 Esc：**停世界 return 之后**（浮层开着时 Esc 归浮层）、**旁听块之后**
    （旁听开着时 Esc 先收字幕）、**移动之前**（靠它短路）；
  - 三个「这一帧不许开菜单」的条件：旁听开着 / 上一帧还有浮层 / 浮层这一帧刚被 Esc 关掉；
  - `move_locked` 加上 `pause_menu.is_open()`。
- `scripts/l10n_en.gd`：只追加 5 条（`暂停` / `继续游戏` / `返回标题` / `退出游戏` / 提示行），
  语言行复用标题页那条 key，没有重复 key。
- 暂停语义**复用 `ending_outro.gd` 的 `_pause_tree()`**（`tree.paused = true` + `_paused_tree`
  只放开自己暂停的树），没有第二套暂停机制。菜单 `process_mode = PROCESS_MODE_ALWAYS`。

## 门禁

`_mdtest/pause_menu_check.gd`（`godot --headless --path . -s res://_mdtest/pause_menu_check.gd`）：

```
PASS P0 pause_menu built and hung under main
PASS P0b pause menu closed at start
PASS P1a ESC opens the pause menu
PASS P1b tree is paused while the menu is open
PASS P1c ESC again closes the pause menu
PASS P1d tree resumed after close
PASS P2a menu open for the freeze test
PASS P2b player frozen 60 frames (2368.0,1864.0 -> 2368.0,1864.0)
PASS P3a HUD hotspot cached in Chinese before switch
PASS P3b L10n.lang -> en after clicking the language row
PASS P3c resume button text -> Resume (got 'Resume')
PASS P3d language row text -> English (got 'Language: English ▼')
PASS P3e HUD hotspot re-translated (got 'Old well')
PASS P3f quit button visible == not web
PASS P3g menu closed
PASS P3h still en after closing the menu
PASS P3i reopening keeps English ('Resume')
PASS P3j switch back to zh
SKIP P4 user:// not writable here (env limit, real machine is fine)
PASS P4s l10n.gd still writes ui/lang to settings.cfg
PASS P5a archive opened for the overlay test
PASS P5b ESC with the archive open does NOT open the pause menu
PASS P5c diary opened
PASS P5d ESC closes the diary
PASS P5e closing the diary with ESC does NOT open the pause menu
RESULT OK fails=0
```

`lab\_preship.cmd` → `PRESHIP_OK`。

## 没做到 / 要留神的

1. **P4 的落盘断言在这台机器上只能 SKIP**：`%APPDATA%\Godot\app_userdata\shift\settings.cfg`
   的 ACL 是 `CodexSandboxUsers: ReadAndExecute`（只有读），Godot 的
   `FileAccess.open("user://...", WRITE)` 返回 null。所以只静态验了「l10n.gd 还在写 ui/lang」。
   真机上这条路和标题页的 T1g 是同一条，标题页能存就能存。
2. **`title_check` 现在 `fails=3`，全是 T1g「内存态 en = 落盘 zh」**。同一个 ACL 根因：
   文件读得到（内容是 `[ui] lang="zh"`）、写不进。本次改动不碰 T1g 的任何一环
   （纯 l10n + 文件系统），属环境限制，非回归 —— 但**在没有写权限的机器上它一直是红的**。
3. **界面没眼睛看过**：headless 下只能验结构、文案、坐标、暂停行为，菜单的实际观感
   （面板高度够不够、四个按钮里的文字有没有顶到边、暗幕浓度会不会太黑）需要人眼过一眼。
   面板 600×428、四个按钮各 52 高，理论上留白充足。
4. **「返回标题」只验了代码路径没验真跳转**：门禁里没点它（会把 test 自己的场景换掉）。
   逻辑是「先 `_pause_tree(false)` 再换场景」，防的是「新场景一进来就是 paused」这个坑；
   真机上建议点一次确认标题页还能按键。
5. **换语言时别的浮层不刷新**：`_on_lang_changed()` 只刷 HUD（重画 + 检视卡重灌译文）。
   档案 / 日记 / 归档表开着时换不了语言（菜单开不出来），所以暂时不需要；但如果以后
   允许「浮层里换语言」，那两个界面的 `_draw` 本来就是现取 `L10nS`，只要 `queue_redraw()`
   就够 —— 现在的写法留给以后的钩子就是 `_on_lang_changed()`。
6. **Esc 与「按住不放」**：main 的 Esc 是轮询边沿，浮层开着的帧会把 `_esc_down` 一并置位，
   所以按住 Esc 关掉档案后不会顺势弹出暂停菜单。这一条只在代码里挡住了，门禁用的是
   「按一下」的姿势，没专门测「按住跨帧」。