# SHIFT · 阈限迁移

> 一个没有人看得见的归档员，在同一座村庄的五个时代之间来回，归档一桩埋了四代人的旧案。

**Space stays frozen. Time moves.** Walk the same village across five eras — 1926, 1951, 1976, 2001, 2026 — and read the case out of what people left behind: a well that was filled in, a geological report that was rewritten, a shop that changed its sign. You cannot change anything. You can only look, compare, and file.

Made with **Godot 4.7** for [GitHub Game Off](https://gameoff.dev/).

![标题页](./docs/screens/01_title.png)

---

## 这是什么

你是一名世界刑侦陈列馆的归档员。没有人能看见你，你也改不动已经发生的事。你唯一的能力是**在同一个空间里切换时间点**——

- **空间冻结**：位置不动，世界随年代整体替换（河改道了、房子盖起来了、路修直了）。
- **时间可动**：按住 `Shift` 进入时间轴，`W`/`S` 推时间，一秒跨二十五年。
- **位置不变**：你在哪一格，切过去还在那一格。这是玩法，也是这个故事本身。

散落在场景里的线索都标着**「未确认」**：它给你方向，不给你答案。这三个字就是玩法的一部分。

| 同一格坐标 · 1926 | 同一格坐标 · 2026 |
|---|---|
| ![1926](./docs/screens/06_same_spot_1926.png) | ![2026](./docs/screens/07_same_spot_2026.png) |

## 截图

| 1951 · 老井与田边（旁听配音进行中） | 1976 · 走进粮站（屋外全黑，只亮这一栋） |
|---|---|
| ![1951](./docs/screens/02_space_well_1951.png) | ![室内](./docs/screens/04_interior.png) |

## 操作

| 按键 | 作用 |
|---|---|
| `W` `A` `S` `D` / 方向键 | 移动 |
| `Shift` | 进 / 出时间轴（空间轴 ⇄ 时间轴） |
| `W` `S`（时间轴内） | 推时间：1926 → 1951 → 1976 → 2001 → 2026 |
| `E` | 检视物件 / 翻开账簿 / 听村民说话 |
| `I` | 归档表（已收集的证物） |
| `M` | 大地图（`Esc` 关闭） |
| `F11` | 全屏 / 小窗 |

## 五个时代

| 年份 | 这一年的村子 |
|---|---|
| 1926 | 老井、老槐、坝下的土坯房 |
| 1951 | 水坝修起来了，田里有人说话 |
| 1976 | 磨坊改成粮站，旧屋开始塌 |
| 2001 | 四合院翻修、水泥路、第一批彩电 |
| 2026 | 笔直的十字路口、小学、封了门的祖宅 |

## 内容规模

| 项 | 数量 |
|---|---|
| 时代 / 地图帧 | 5 |
| 房屋 | 22 栋（含两态复用的磨坊、不可进入的空壳房） |
| 家具（全部有独立贴图，非色块） | 661 件 |
| 村民（会说话，随年代换人） | 6 位 / 12 处站位 |
| 旁听台词 | 6 处 × 4 句，中/英双语音 |
| 回归套件 | 47 套 |

## 运行

需要 **Godot 4.7**（项目 `config_version=5`，视口 1280×720）。

```bash
git clone https://github.com/lyhtakeashot/liminal-shift.git
# 用 Godot 4 打开仓库根目录的 project.godot，按 F5
```

导出：

```bash
godot --headless --path . --export-release "Windows Desktop" build/windows/shift.exe
godot --headless --path . --export-release "Web" build/web/index.html
```

> 界面与旁听语音支持**简体中文 / English**，标题页「设置 → 语言」切换。

## 目录

```
.
├── project.godot
├── scenes/                主场景、世界场景（按帧烘焙）、标题页
├── scripts/               时间轴、世界渲染、相机、HUD、玩家、归档表、旁听、音频
├── data/                  frames.json（五帧地图）、npc.json、quiz/台词数据
├── assets/
│   ├── village/houses/    房屋外壳（base + roof 两层）
│   ├── village/props/     道具与家具（原作者绘制）
│   ├── village/props2/    参数化生成的家具（补齐 661 件覆盖）
│   ├── village/scene/     河、路、田、井、树、地板
│   ├── npc/               村民立绘（32×32）
│   ├── player/            主角精灵表（32×64 帧）
│   ├── audio/             音效、环境音、旁听语音（zh / en）
│   └── fonts/             Noto Sans SC（OFL 1.1）
├── _ref/                  房屋设计数据与资源生成脚本
├── _mdtest/               回归套件与验收截图
└── docs/                  设定、玩法、流程表、截图
```

## 技术说明

- 纯 2D、GDScript，无第三方运行时依赖。
- **一格 = 32px**，所有素材宽高为 32 的整数倍，像素画（无抗锯齿、无渐变）。
- 世界由 `data/frames.json` 驱动（地标 / 房屋 / 热点），房屋几何由 `_ref/houses/houses_data.json` 的 `wings / partitions / doors / gate` 推导，**碰撞与画出来的墙逐格同源**。
- 渲染为「底边 y 排序 + 南/东墙半高」的伪 3D 遮挡；家具实体化后沿边滑动。
- 进屋后切换为**室内视图**：只画这一栋，其余纯黑；切帧时坐标 1:1 不变。
- 47 套回归覆盖可达性、场景烘焙、相位重合、深度排序、NPC 站位、旁听区域、音频接线、本地化、门洞可达、家具覆盖与像素规范。

## 参与共创

欢迎补充像素素材：

1. **像素单位**：一格 32px，尺寸均为 32 的整数倍，硬边无渐变。
2. **去向**：房屋 `assets/village/houses/`，家具道具 `assets/village/props/`，场景 `assets/village/scene/`。
3. **提交**：不要直接推 `main`——

```bash
git checkout -b art/你的名字
git add assets/village/
git commit -m "添加 XX 素材"
git push origin art/你的名字
```

然后在网页上开 **Pull Request**。

## 第三方资源与许可

- 字体：**Noto Sans SC**（Variable），SIL Open Font License 1.1，见 `assets/fonts/OFL.txt`。
- 音效与环境音：项目内脚本程序化合成（`tools/gen_audio.py`）。
- 旁听配音：第三方 AI 语音合成（未克隆任何真人声线），经 `tools/process_voice.py` 做峰值归一化；台词与角色为原创。
- 其余图像素材均为本项目自制（程序生成或手绘）。

## 参赛

本项目为 **GitHub Game Off** 参赛作品。故事、文本与代码版权归作者所有；共创者保留其素材署名权。

---

## English

**SHIFT** is a pixel narrative game about an archivist nobody can see.

- **Space stays frozen; time moves.** Press `Shift` to step out of space and push through five eras (1926 → 1951 → 1976 → 2001 → 2026) without leaving the tile you stand on.
- **You cannot change anything.** The village moves around you: a well gets filled, a report gets rewritten, a shop changes its sign.
- **Everything is marked "unconfirmed".** Clues point you in a direction and refuse to give you the answer.

**Controls** — `WASD`/arrows move · `Shift` enter/leave the timeline · `W`/`S` push time · `E` inspect / read / listen · `I` archive · `M` map · `Esc` pause & settings · `F11` fullscreen.

**Running it** — Godot 4.7, open `project.godot`, press F5. UI and voice-over ship in Simplified Chinese and English (title screen → Settings → Language).

**Tech** — pure GDScript 2D, 32px tile grid, world driven by `data/frames.json`, procedural building geometry shared by rendering and collision, 47 regression suites guarding world reachability, baking, depth sorting, doors, audio wiring and localisation.