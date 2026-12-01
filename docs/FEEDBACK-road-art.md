# FEEDBACK 路面贴图按年代重画（road_a1..a5）· 2026-12-01

用户口径：「道路的美术也需要提升，现在的道路太简陋了，单纯是色块」。
只动路面这一层：`scripts/asset_draw.gd` 的五处路径 + 五张新 PNG。`world_view.gd` / `data/**` /
`timeline.gd` 一个字没碰。

## 1. 为什么原来「简陋」

两层原因叠在一起：

- **贴图本身是伪造的**：旧 `road_tiles_l8.png` / `road_a5_tiles_l8.png` 都是 32×32，
  1024 个像素里 999 个同色，只有 19 / 6 个像素是另两色 ⇒ 平铺出来就是一块纯色地板。
  `_mdtest/tile_wire_check.gd` 的「格内颜色数 ≥3」就是为这种假贴图设的闸。
- **A1–A4 共用同一张**：1926 年的土路和 2001 年的柏油路长得一模一样。「按年代演进」这条
  叙事在脚下完全看不出来，这本身就是简陋。

## 2. 交付：五张 96×96 无缝瓦（程序生成，非图像模型）

生成脚本 `lab/_mk_road.py`（PIL + numpy，纯噪声/团块，无 AI 参与；道路必须严格无缝，
生成模型画不出可平铺的图）。

| 帧 | 文件 | 路面 | 关键元素 | 色数 |
| --- | --- | --- | --- | --- |
| a1_1926 | `road_a1_tiles.png` | 土路 | 两道车辙（辙底深、上沿有被挤起来的浮土棱，宽度沿路抖 1px）+ 26 处碎石 + 干草根 | 9 |
| a2_1951 | `road_a2_tiles.png` | 夯土 + 碎石 | 被踩实的松散暗斑 + 42 处碎石（比 A1 密）+ 3 块带暗边的砖渣 + 与 A1 同位置但更浅的车辙 | 10 |
| a3_1976 | `road_a3_tiles.png` | 水泥 / 砂石 | 32px 板块接缝（1px 过渡 + 1px 最深）+ 板心踩亮（中心与形状逐板随机）+ 砂眼 + 从缝里长出 5..9px 的发丝裂 | 8 |
| a4_2001 | `road_a4_tiles.png` | 旧柏油 | 龟裂网（主裂沿路走向 + 横向连通裂 + 分支）+ 22×15 齿边修补补丁（补缝只在下/右两沿）+ 老化露出的骨料 | 9 |
| a5_2026 | `road_a5_tiles.png` | 新柏油 | 颗粒严格均匀（骨料亮/暗各 2.6%）+ 两团很淡的油渍；无裂缝、无补丁、边缘最齐 | 8 |

色板全部 8..10 色、低饱和：土色系沿用路面现状 `(126,100,64)` 作 A1 基色
（A2 提亮到 `(133,111,78)`，夯过更干），柏油系沿用 `(72,71,66)` 作 A5 基色
（A4 老旧提亮到 `(84,82,75)`），水泥 `(148,144,134)`。96×96 = 32 的 3 倍，
`draw_texture_rect(..., tile=true)` 按纹理尺寸重复 ⇒ 花纹周期从 32 拉到 96。

**四边缝合**：末列 = 首列、末行 = 首行（逐像素相同，脚本每次生成都自检并打印
`edgeLR=0 edgeTB=0`）；所有特征坐标对 96 取模绕回，跨接缝的画不会断。

## 3. 一个坑：A1–A3 的平铺相位每 32px 归零

`world_view.gd:299-307` 对每个 `road:true` 的 rect 单独调
`draw_texture_rect(rtex, rect, true, sc)`，相位从**这个 rect 的原点**起算。
A1–A3 的路是成百上千个 **32 宽 × 64 高**的小 rect 串起来的 ⇒ 横向相位每 32px 归零、
纵向每 64px 归零，96 的超瓦在它们身上只显示「左上 32×64 窗口」并重复。

对策（不改 world_view 的前提下）：车辙、接缝这些**横贯整条路**的低频内容按 32 周期画
（`put32()`，相位切在哪儿都接得上）；碎石、颗粒、草根这些 1..4px 的高频按 96 周期随机撒
（高频被切断本来就看不见）。A4/A5 的主路是单条 1744×128 的大 rect，相位不重启，96 真正生效。

**遗留**：① 环道（`路` polygon，`_poly_rects` 逐 32px 行合并段）纵向相位同样逐行归零，
只显示瓦片第 0..31 行；② A4 的修补补丁在 96 周期下每 96px 一块。两者都要改
`world_view.gd` 的绘制方式（世界坐标对齐 UV，或给大 rect 单独用长条贴图）才能根治，
本轮白名单不允许，登记在这里。

## 4. 验收（全绿）

- `_mdtest/tile_wire_check.gd`（**窗口模式**）：`TILE_WIRE_CHECK_DONE fails=0 gaps=0 checks=46`。
  五帧 `rect[公路]` 的 32×32 格内颜色数 5 / 4 / 6 / 6 / 8（原来 1 = 色块 ⇒ 会红）。
- `_mdtest/asset_draw_check.gd`：`ASSET_DRAW_CHECK_DONE fails=0`。
- `_mdtest/house_art_check.gd`：`checks=99 fails=0`。
- `_mdtest/greybox_check.gd`：逐位不变 —— `standable=9665 to_a5=8243
  blocked_at_step=[145,118,768,391] band 240/240`，`REACH_OK=true`。
- 截图：`lab/_shots/road_a1.png` … `road_a5.png`（1280×720，站在主路上）+
  `lab/_shots/road_zoom_a5.png`（主路中线 320×180 NEAREST 4×）。

## 5. 复现

```
python lab/_mk_road.py            # 重生五张瓦 + 两张预览（_road_tiles_1x/4x.png）
cmd /c "lab\_imp.cmd"             # 重导入（见下：只跑 --import 不会重扫改动过的 PNG）
cmd /c "lab\_t.cmd win tile_wire_check.gd"
```

**重导入的可靠姿势**：先放一个临时 png → `--import` → 删掉它 → 再 `--import`。
另外用 PowerShell 的 `& godot *> log` 重定向抓不到输出（本机沙箱下 0 字节），
要走批处理里的 `> log 2>&1`（`lab/_imp.cmd`、`lab/_t.cmd` 就是干这个的）。

## 6. 截图脚本的两个坑（写 `-s` 截图脚本的人会撞上）

1. `-s` 脚本的 `_init` 早于 autoload 注册，直接 `load("res://scenes/main.tscn")` 会在
   `main.gd` 的 `Aud.play(...)` 处编译失败 ⇒ `_init` 第一行先 `await process_frame`。
2. 相机是平滑跟随，`set_target()` 不瞬移；截图前要 `cam.call("_track_clamped", pos, true)`。
   角色（`CameraRig/Player`）在世界里的绘制位置来自 `world.set_player_state()`，而它由
   `main._process_space()` 每帧推 —— `-s` 脚本里这条链慢一拍（实测截图上角色停在上一次
   设定的坐标）。解法：对同一目标位置抖 1px 连推六次 `set_player_state`，每次都算「变了」
   每次都重画，落点与目标差 ≤1px。见 `lab/_shots/_shot_road5.gd`（按 `lab/*` 被
   .gitignore 忽略，未入库）。