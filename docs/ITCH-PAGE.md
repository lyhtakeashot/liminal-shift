# itch.io 投稿页（S1）— 可直接复制粘贴

> 用途：itch.io「Edit game」表单逐字段填。英文区上传用，中文区留档对照。
> 状态：**定稿**（2026-12-01 23:00）。所有数字都对着当前 build 核过，改包后只需重核「内容规模」一段。

---

## 1. Basic info（表单左侧那些字段）

| 字段 | 填什么 |
|---|---|
| Title | `SHIFT` |
| Project URL | `shift-liminal`（→ `xxx.itch.io/shift-liminal`） |
| Classification | Game |
| Kind of project | Downloadable + HTML |
| Release status | Released |
| Pricing | No payments（免费） |
| Platforms | Windows, Web |
| Genre | Adventure · 次选 Puzzle |
| Tags | `pixel-art` `narrative` `time-travel` `mystery` `exploration` `short` `godot` `game-off-2026` |
| App store link | 留空 |
| Community | 关 |
| Comments | 开（评审偶尔留言，回不回都行） |

**Cover image**：`assets/art/cover_page_1260x1000.png`（1260×1000，含标题）
**列表缩略图**：`assets/art/cover_itch_630x500.png`

## 2. Short description（列表页那一行，抄这段）

```
An archivist nobody can see. Five eras of one village. Walk, Shift through time, and piece together a family's unfinished story — without ever moving.
```

## 3. Screenshots（上传 5 张，1280×720 实机）

1. `docs/screens/01_title.png` — 标题页（封面 + 语言设置）
2. `docs/screens/02_space_well_1951.png` — 1951 老井，主角与村民同屏
3. `docs/screens/03_time_axis.png` — 时间轴（同一位置的色差叠像）
4. `docs/screens/06_same_spot_1926.png` — 1926 同一处
5. `docs/screens/07_same_spot_2026.png` — 2026 同一处

> 06/07 是**同一坐标**的两个年代，放在一起才看得出机制，别打乱顺序。

## 4. Description（正文，抄这段 Markdown）

```markdown
**You are an archivist nobody can see.**

You cannot change what happened. You can only stand in one place and change *when* it is.

Space stays frozen. Time moves. Walk the same village across **1926, 1951, 1976, 2001 and 2026**, and press `Shift` to watch the same well, the same house, the same road answer differently.

### What you do

- **Shift between five eras without moving an inch.** The village rearranges itself around you: buildings rise and fall, roads get paved, a well gets filled, a river gets diverted.
- **Inspect** objects, ledgers, foundations and plaques. Everything you find is marked *unconfirmed* — it points you somewhere, it does not hand you the answer.
- **Listen.** Two villagers standing in the same place argue about the same night, fifty years apart.
- **Fill the archive.** What you bother to confirm decides what you understand at the end.

### The story in one line

> A well was filled in. A report was rewritten. Someone paid thirty silver dollars to keep a mouth shut — and four generations kept paying.

### Controls

| Key | Action |
|---|---|
| `WASD` / arrows | walk |
| `Shift` | enter / leave the time axis |
| `W` `S` (on the time axis) | move between eras |
| `E` | inspect · listen |
| `I` | evidence archive |
| `M` | village map |
| `Esc` | pause · settings · language |
| `F11` | fullscreen |

### Notes

- Built for **GitHub Game Off 2026** with **Godot 4.7**.
- Roughly **30–45 minutes**: five eras, one village, one continuous story.
- Windows download and a Web (HTML5) build in the browser.
- **Chinese and English are both fully playable** — text, UI and voiced lines. Switch on the title screen or in the pause menu.

### Credits

- Design, code, writing, world data: the team (2 people).
- Pixel art: hand-drawn and generated in-project from our own palette.
- Voice: synthesized with a commercial TTS service. No real person's voice was cloned.
- Audio: synthesized in-project and CC0 sources — see `CREDITS.md` in the download.
- Font: Noto Sans SC (SIL Open Font License 1.1).
- Every asset was made during the jam period.
```

## 5. 上传前 8 条清单

- [ ] Windows 包：解压后双击 `shift.exe` 即跑，`shift.pck` 必须与它同级
- [ ] Web 包：zip，`index.html` 在**根目录**，不是套一层文件夹
- [ ] 两个包从**同一个 commit** 导出（`git log -1` 记下哈希，写进下载页说明）
- [ ] `CREDITS.md`、`LICENSE` 与 `README.md` 一起打进 zip
- [ ] 页面里**不要**出现「prototype / WIP / 未完待续」
- [ ] 中英切换在标题页和 `Esc` 菜单里各试一次
- [ ] 至少完整通关一次，确认结局能出
- [ ] 上传后自己在浏览器里点开 Web 版跑 30 秒（itch 的 iframe 尺寸和我们不一样）

## 6. 内容规模（评审看得到的分量，写进 devlog 或 README 都行）

| 项目 | 数量 |
|---|---|
| 年代 | 5（1926 / 1951 / 1976 / 2001 / 2026） |
| 可走地图 | 5 张全图 + 屋内独立视图 |
| 房屋 | 22 栋，可按年代剖开看室内 |
| 家具 | 661 件，全部可检视/行走判定的实体 |
| 可探索检视点 | 70+ |
| 村民 | 6 位，12 处站位 |
| 旁听对话 | 6 处 × 4 句，中英双语音 |
| 文本 | 中文 + 英文各 300+ 条 |
| 自动化测试 | 47 套回归（地图可达性 / 渲染顺序 / 音频接线 / 本地化 / 房屋几何…） |

## 7. 中文原文（对照，不上传）

> **你是一名谁也看不见的归档员。**
> 你改不了一件事，你只能站在同一个地方，改变「现在是哪一年」。
>
> 空间冻结、时间可动、位置不变——这既是玩法，也是故事本身。
> 一口井被填了，一份报告被改写，有人用三十块银元买过一次沉默，然后四代人一直在付。

## 8. 投稿时对外说的三句话（devlog 首段备选）

1. 这个 jam 的主题我们理解成「时间不是背景，是空间的一层」。
2. 机制只有一个动词：`Shift`。但每换一次年代，同一个坐标要重新回答一次「这里是什么」。
3. 所有资产在赛期内完成，包括 5 张年代地图、22 栋可进入的房屋、661 件家具。