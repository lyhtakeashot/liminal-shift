# itch.io 页面草稿（S1）

> 用途：直接复制粘贴到 itch.io 的「Edit game」表单。英文为主（Game Off 评审用英文），中文原句留在本文件供对照。
> 状态：草稿，等最终打包后校对按键与平台。

---

## Basic info

| 字段 | 填什么 |
|---|---|
| Title | `SHIFT` |
| Project URL | `shift-liminal`（itch 的 `xxx.itch.io/shift-liminal`） |
| Classification | Game |
| Kind of project | Downloadable + HTML |
| Release status | Released |
| Pricing | No payments（免费） |
| Platforms | Windows, Web |
| Genre | Adventure / Puzzle（次选：Narrative） |
| Tags | `pixel-art`, `narrative`, `time-travel`, `exploration`, `mystery`, `short`, `godot`, `game-off-2025` |
| App store link | 留空 |
| Community | 建议关（赛期没人管） |

## Short description（列表页那一行，≤160 字符）

> **SHIFT** — An archivist nobody can see. Five eras of one village. Walk, Shift through time, and piece together a family's unfinished story.

## Cover image

`assets/art/cover_page_1260x1000.png`（1260×1000，含标题）
列表用缩略图：`assets/art/cover_itch_630x500.png`

## Screenshots（建议 5 张，1280×720）

1. 1926 沈家院内 · 老槐与老井（主角与 NPC 同屏，体现 chibi 比例）
2. 1951 田边 · 旁听字幕（对话框 + 两个 NPC）
3. 1976 磨坊 · 检视「水簿」双页（左假本 / 右真本）
4. 2001 超市工地 · 三层水泥封层
5. 2026 十字路口 · 山体与隧道口

> 每张上传前先确认是**实机截图**（Godot 窗口 1280×720 抓的），不要用我画的顶视图示意图。

## Description（正文，Markdown）

```markdown
**You are an archivist nobody can see.**
You cannot change what happened. You can only stand in one place and change *when* it is.

Space stays frozen. Time moves. Walk the same village in **1926, 1951, 1976, 2001 and 2026**, and press `Shift` to watch the same well, the same house, the same road answer differently.

### What you do
- **Shift between five eras** without moving an inch — the village changes around you.
- **Inspect** objects, ledgers and foundations. Everything you find is marked *unconfirmed*: it points you somewhere, it does not tell you the answer.
- **Listen** to villagers. Two people in the same place argue about the same night — across fifty years.
- **Fill the archive.** The ending you get depends on what you bothered to confirm.

### The story in one line
A well was filled in. A report was rewritten. Someone paid thirty silver dollars to keep a mouth shut — and four generations kept paying.

### Controls
`WASD` / arrows move · `Shift` shift era · `E` inspect / listen · `I` archive · `F11` fullscreen

### Notes
- Made for **GitHub Game Off** with **Godot 4**.
- ~30–45 minutes, five eras, one ending path with several outcomes.
- Windows build and Web (HTML5) build both available.
- Chinese and English text/voice are both included; switch in the title screen.

### Credits
Design, code, writing, level data: the team.
Pixel art: hand-drawn and procedurally generated in-project.
Voice: synthesized with a commercial TTS service (no real person's voice was cloned).
Music and ambience: synthesized in-project / CC0 sources — see `CREDITS.md`.
Font: Noto Sans SC, SIL Open Font License 1.1.
```

## Upload 前检查清单

- [ ] Windows 包解压后双击即跑（`shift.exe` 与 `shift.pck` 必须同级）
- [ ] Web 包上传的是 zip，`index.html` 在根目录
- [ ] 两个包都从**同一个 commit** 导出
- [ ] `CREDITS.md` 与 `LICENSE` 一起打进 zip
- [ ] 页面里不写"未完待续/原型"这类词（评审会当成未完成）
- [ ] 中英两版都能从标题页切（`Language` 按钮）
- [ ] 试玩时至少一次完整通关，确认结局能出来

## 中文原文（对照，不上传）

> 你是一名世界刑侦陈列馆的归档员——没有人能看见你，你也无法改变已经发生的事。你唯一能做的，是在同一片空间里切换时间点，观察同一个地方在不同年代留下的痕迹。
>
> 空间冻结、时间可动、位置不变——这既是玩法，也是故事本身。