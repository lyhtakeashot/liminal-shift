# 任务书 · 地图装饰 v1（山 / 围栏 / 空房）草稿

> 作者：lead。执行：子代理 `d1-dress`。
> 这是**给用户看的草稿**，不是定稿。几何必须可一键重生成、可调。

## 0. 一句话目标

给 a1–a5 五帧补上「山、围栏、空房」三类装饰，让地图不再是空地一片；**三类装饰的实心footprint 在五帧里必须逐格完全一致**。

## 1. 铁律（用户原话，违反即返工）

> 「空气墙（包括装饰房、山、围栏等等）5张地图的尺寸需要完全一致，不然玩家在有空气墙的位置切换时间就会出现卡墙的 bug」

落地成三条：

1. **实心几何五帧同一份**：同一个装饰在 a1..a5 里的 rect/polygon 顶点坐标**逐字节相同**。视觉可以不一样（颜色、label 文案），几何不许不一样。
2. **不许有「看不见的墙」**：五帧同一位置都必须画得出东西（贴图或色块），不许只在 a4 画、a1 是空气墙。
3. **零卡墙**：跑完必须 `MISMATCH = 0`（定义见 §4 D1）。

现状（我量的，可复现）：只看 `shapes` 的实心格数 `a1/a2/a3=1197`、`a4/a5=1205`，**a4/a5 比前三帧多 8 格**；跨帧卡墙格数 `a1→a4 = 8`，其余 0。`type:"house"` 的房屋另算（在 `_ref/houses/houses_data.json`）。你新增的装饰**不许增加这个差额**。

## 2. 加什么（三档，各给数量与示意）

先做**一版能看懂的草稿**，不要追求好看：

- **山**：`type:"polygon"`,`solid:true`, `label:"山"`。沿地图四周与南半空地成组摆放，每座 8~14 格宽、5~9 格高。**必须留出村口与主路通道**。
- **围栏**：`type:"rect"`,`solid:true`, 1 格厚（32px）。沿田埂、院墙、空地边界成段摆放，段与段之间留 2 格以上的口子当门。
- **空房**：`type:"house"`,`solid:true`，在 `_ref/houses/houses_data.json` 里加新的 shell（不可进入、无门、无 interior）。**空的**：没有家具、没有 interior 场景、热点文案写「门锁着/里头空的」。摆在南半空地里，沿主路两排。

数量建议（草稿够了就停，别刷满）：山 ≥ 6 座、围栏 ≥ 8 段、空房 ≥ 4 间，分布到 a1–a5 共用的坐标上。

## 3. 不许碰的

- 起点 `start_pos (2048,1864)` 与它周围 3 格。
- 任何 hotspot 圆心 ±2 格；任何 NPC 站位 ±2 格；旁听 zone 圆心 ±8px（H9 门禁会红）。
- 主路（gy44–46 的东西主路）、A4/A5 竖车道 `x=1984..2112`、环道带、环岛内岛。
- 房屋门口通道（现有 house 的 door 朝向那一侧至少留 2 格）。
- `scripts/**` 一行都不许动（渲染层不用改：`label:"山"` 走 `_draw_prop` 的色块分支，`house` 走现成房屋绘制）。

## 4. 门禁（自己跑，把数字贴进反馈）

- **D1 零卡墙**：把五帧的全部实心形状（含 `type:"house"`，house 尺寸从 `houses_data.json` 读）栅格化成 150×112 格，任意两帧 `free_in_A && solid_in_B` 的格数 **必须是 0**。脚本 `lab/_dress_verify.py`，输出 `MISMATCH=<n>`。
- **D2 可达性不回退**：`greybox_check` 必须 `REACH_OK=true`、`UNEXPLAINED_BLOCKS=0`；`to_a5` 仍能到达；`blocked_at_step` 允许变（墙多了路会变）。
- **D3 换帧后没人卡住**：写一条用例，对 5 帧 × 5 帧的每个 (A,B) 组合，取 A 帧所有 standable 格中心，切到 B 帧后 `is_walkable()` 必须仍为 true（这条等价 D1，但用引擎真判定，别只信脚本）。
- **D4 六套回归**：`scene_bake`（重烘后 checks 会变，记新数）、`phasing`、`sort`、`npc`、`hearsay`、`interior` 全 `fails=0`。
- **D5 视觉**：重画五张顶视图 `lab/_shots/dress_a{1..5}.png`（用我现成的 `lab/_map_render2.py`，改一下路径即可），另加两张实机截图（村口、南半空地）。

## 5. 交付物

- `lab/_dress_v1.py`：**带 `--write` 才落盘**，无参数时只打印计划（每帧加几座山/几段围栏/几间房、坐标表）。幂等：重复跑结果一致。
- `data/frames.json`：只增不改（现有形状一字节不动）。
- `_ref/houses/houses_data.json`：只新增 shell。
- `scenes/world/a1_1926.tscn` … `a5_2026.tscn`：重烘（`tools/bake_world_scene.gd -- --frame <id>`）。
- `docs/FEEDBACK-dress-v1.md`：加了什么、坐标表、D1–D5 实测数字、你自己觉得哪块丑。
- 单独 commit：`feat(map): 装饰草稿 v1（山/围栏/空房）`。**不许 push**。

## 6. 环境（照抄，别自己猜）

```
GODOT = D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe
跑法：cmd /c "\"<GODOT>\" --headless --path . -s res://_mdtest/<name>.gd > lab\_out.txt 2>&1"
重定向必须用 cmd /c；PowerShell 的 > 写 UTF-16 会把文件写成二进制。
改完 assets/** 或 data/** 后跑探针前，先 godot --headless --path . --import。
data/frames.json 不要用 PowerShell 的 ConvertFrom-Json 读（GBK 解码失败），用 python 或 read 工具。
```

## 7. 停下来的条件

做完 §2 草稿 + §4 全绿就停，**不要自己扩展**到我没想到的位置。有判断不了的地方写在反馈 §5「要 lead 裁定」，我拿去问用户。