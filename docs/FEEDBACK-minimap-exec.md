# FEEDBACK · 小地图烘焙 + M 键全屏大地图（minimap-exec）

> 执行者：minimap 子智能体 · 2026-11-29
> 任务书：`docs/PROMPT-minimap-exec.md`（§1–§5 小地图，§6 M 键大地图）
> 结论：**交付完成。** `MINIMAP_CHECK 52/52`、`MAP_VIEW_CHECK 63/63`，12 套相关门禁全绿。

---

## 1. 做了什么

| 产物 | 说明 |
| --- | --- |
| `lab/_mk_minimap.py` | 唯一烘焙脚本。读 `git show HEAD:data/frames.json` + `_ref/houses/houses_data.json`，**同一段矢量绘制跑两遍**，只是 `scale`/线宽/是否标名字不同 |
| `assets/ui/minimap_a{1..5}_*.png` | HUD 小地图底图，**400×300 固定**（4800×3600 世界 → 12:1） |
| `assets/ui/mapbig_a{1..5}_*.png` | M 键大地图底图，**1200×900 固定**（4:1），额外烘了房屋名与地标名 |
| `assets/ui/*.png.import` | 10 个，`--import` 生成（`.gitignore` 注释要求提交） |
| `lab/_minimap_bake.json` | 烘焙清单：md5 / 尺寸 / alpha / 非底色比例 + `idempotent`，`minimap_check` 的 G5 拿它当基准 |
| `scripts/hud.gd` | **只动**小地图常量表（`MINIMAP_TEX`）与 `_draw_minimap()`；`minimap_rect()` / `minimap_point()` / `sync_player()` 一行没碰 |
| `scripts/map_view.gd` | 新文件，M 键全屏大地图浮层（照 `diary_view.gd` 的姿势） |
| `scenes/main.tscn` | `load_steps 7→8`、加 `map_view.gd` 的 ext_resource、加 `MapView` 节点（`mouse_filter=2`） |
| `scripts/main.gd` | 只加 2 行：`@onready var map_view: Control = $MapView`，以及「停世界」判断里的一行 `or (map_view != null and map_view.is_open())` |
| `_mdtest/minimap_check.gd` | G1–G5，52 条断言 |
| `_mdtest/map_view_check.gd` | G6–G9，63 条断言 |

**大地图不是小图放大**：两条分辨率各自跑一遍矢量代码，线宽按比例取（12:1 → 1px，4:1 → 2px），栅格化密度是真不同。G6 有一票「大图与小图 md5 重叠 0 张」把这条路钉死。

## 2. 烘焙的取色与取舍（照任务书 §2.1）

底色 `#3a352c`；河 `#38506b`；路 `#6d6350`（3px）；田 `#5d5b3b`；山/崖 `#4a453c`；房屋 `#241f1a` + 1px `#0f0d0b` 描边；地标 2×2 `#c9a45c`。绘制顺序：底色 → 田 → 河/岛/崖/隧道多边形 → 路 → 坝 → 房屋 → 地标点 →（仅大图）名字。

几个实测定下来的细节：

- **崖的轮廓多边形是自交的**（左侧、右侧、下边三条带共用顶点），PIL 的 `polygon()` 用 even-odd 填充，中间那块大洞正好被判定成外部 —— 不用手写裁剪就能得到「一圈山把村子围住」的效果。
- **房屋尺寸不能只看 `lot` 正负向**：`lot=[x0,y0,x1,y1]` 是**闭区间**格坐标，边长要 `(x1-x0+1)*32`，差 1 格就是 32px 错位（`scripts/house_shape.gd:462-467` 的 `lot_rect()` 是同一套口径）。
- **`路标` 没画**：16×32 的指示牌在 12:1 下不到 1.5px，画上去只会变成脏点；它也不是 `road:true`，所以不会被当道路误吞。
- **`坝` 单独一色**（`#4f4438`），比路深、比房屋浅，读图时能和房屋分开。
- **PNG 存成 RGBA 而非 RGB**：G1 要求「alpha 覆盖率 > 60%」，RGB 图 `get_pixel().a` 恒为 1 也能过，但那样这条门禁就是空转；RGBA 存法让「图不是透明空壳」这件事真的被验到。
- **名字只烘在大图上**：9px 中文在 400×300 的小地图里根本放不下（房屋名最长的「陆家（一字形）」有 7 个字）。

## 3. 门禁原始输出（关键行）

### 3.1 烘焙（`lab/_mk_minimap.py --check`，对磁盘上已有的图逐字节比对）

```
mapbig_a1_1926.png           1200x900  md5=b70308334706506cdb98d5461d7c5060  alpha=100.0%  altered= 92.8%
mapbig_a2_1951.png           1200x900  md5=2af695f40aba5d64b3fbd55a2704f115  alpha=100.0%  altered= 92.8%
mapbig_a3_1976.png           1200x900  md5=03d57f1bdfebef8ef6f8372d07243bea  alpha=100.0%  altered= 92.8%
mapbig_a4_2001.png           1200x900  md5=3a45bf82c0e559b73dc742cddcce67f1  alpha=100.0%  altered= 92.8%
mapbig_a5_2026.png           1200x900  md5=a8ae5e97e3c734b3387bf13800b43d0b  alpha=100.0%  altered= 92.8%
minimap_a1_1926.png           400x300  md5=5c30d7f4fe2dcdec958740359bf9b6a6  alpha=100.0%  altered= 92.8%
minimap_a2_1951.png           400x300  md5=8a8ba713bd5dd79fd1effc4c31576c08  alpha=100.0%  altered= 92.8%
minimap_a3_1976.png           400x300  md5=6a2ad28fdf334dbdfd293fa0c961627c  alpha=100.0%  altered= 92.8%
minimap_a4_2001.png           400x300  md5=427640f93d45513823461941fffdfeb1  alpha=100.0%  altered= 92.8%
minimap_a5_2026.png           400x300  md5=130c031badf4c1bef035a7930e9cf287  alpha=100.0%  altered= 92.8%
IDEMPOTENT=True BAD_SIZE=0 FILES=10
CHECK=OK
```

### 3.2 `_mdtest/minimap_check.gd`（G1–G5）

```
SOURCE lab/_minimap_bake.json -> ["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]
PASS G2 MINIMAP_TEX 有五条（实际 5：["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]）
PASS G2 frame_id a1_1926 能在 MINIMAP_TEX 里解出纹理
PASS G2 MINIMAP_TEX 的键 == frames.json 的帧 id（["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]）
PASS G2 帧 id 与设计常量一致（["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]）
PASS G1 a1_1926 尺寸 = 400x300（实际 400x300）
PASS G1 a1_1926 alpha 覆盖率 100.0% > 60%
PASS G1 a1_1926 有内容（非底色像素 92.8% > 5%）
PASS G4 至少比较了 4 对（实际 10 对）
PASS G4 五张两两不同（不同 5 / 总 5 张，重复对 0）
PASS G3 minimap_point(0,0) 在框内（(1064.0, 52.0) in [P: (1064.0, 52.0), S: (200.0, 150.0)]）
PASS G3 minimap_point(world_size) 在框内（(1264.0, 202.0) vs end (1264.0, 202.0)）
PASS G3 框的宽高比 == 世界宽高比（1.3333 vs 1.3333）
PASS G3 框仍是 200x150（MINIMAP_W/H 没被改，实际 (200.0, 150.0)）
PASS G5 烘焙幂等：两次烘焙逐字节相同（manifest idempotent=true）
PASS G5 磁盘上的图 == 烘焙记录（对不上 0 张：[]）
PASS G5 五张全部对得上（5/5）
MINIMAP_CHECK checks=52 fails=0
```

### 3.3 `_mdtest/map_view_check.gd`（G6–G9）

```
PASS G6 MAPBIG_TEX 有五条（实际 5：["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]）
PASS G6 大地图与小地图的帧 id 完全一致（["a1_1926", "a2_1951", "a3_1976", "a4_2001", "a5_2026"]）
PASS G6 a1_1926 尺寸 = 1200x900（实际 1200x900）
PASS G6 a1_1926 有内容（非底色 65.0% > 5%）
PASS G6 a2_1951 有内容（非底色 65.6% > 5%）
PASS G6 a3_1976 有内容（非底色 68.0% > 5%）
PASS G6 a4_2001 有内容（非底色 64.3% > 5%）
PASS G6 a5_2026 有内容（非底色 70.5% > 5%）
PASS G6 五张大地图两两不同（不同 5 / 总 5 张）
PASS G6 大图与小图不是同一张（重叠 0 张，应为 0）
PASS G9 main.tscn 有 MapView 节点
PASS G9 MapView 挂的是 map_view.gd
PASS G9 开局没开着（不瞎弹窗）
PASS G9 HUD 小地图几何没被动过（(200.0, 150.0)）
PASS G7 对照：没开图时按 → 能走（位移 5.8）
PASS G7 按 M 打开大地图
PASS G7 打开后节点可见（_draw 才有东西可画）
PASS G7 开着图时方向键不动玩家（位移 0.000，期望 0）
PASS G7 开着图时 player.walking 被掐掉
PASS G7 按 Esc 关掉大地图
PASS G7 关掉后方向键恢复（位移 5.8）
PASS G7 再按 M 又打开
PASS G7 按 M 关闭（开与关同一个键）
PASS G8 开着时从主流程读到了当前帧 id（a5_2026）
PASS G8 推一格时间轴后 frame_id 变了（a5_2026 -> a4_2001）
PASS G8 显示的图跟着换了（md5 6b76e025 -> ddb22c44）
PASS G9 开着图时 HUD 收起（hud.visible=false）
PASS G9 关掉后 HUD 回来了（hud.visible=true）
MAP_VIEW_CHECK checks=63 fails=0
```

### 3.4 回归（12 套，本次全跑）

```
minimap_check         exit=0  MINIMAP_CHECK checks=52 fails=0
map_view_check        exit=0  MAP_VIEW_CHECK checks=63 fails=0
hud_layout_check      exit=0  HUD_CHECK_DONE fails=0
scene_bake_check      exit=0  SCENE_BAKE_CHECK_DONE fails=0 checks=3064
greybox_check         exit=0  REACH_OK=true（卡点全部可解释）
phasing_check         exit=0  PHASING_CHECK_DONE fails=0 warns=0
sort_check            exit=0  SORT_CHECK_DONE fails=0
npc_check             exit=0  NPC_CHECK_DONE fails=0
asset_draw_check      exit=0  ASSET_DRAW_CHECK_DONE fails=0
diary_check           exit=0  DIARY_CHECK_DONE fails=0
evidence_archive_check exit=0 EVIDENCE_CHECK_DONE fails=0
ending_wire_check     exit=0  ENDING_WIRE_CHECK_DONE fails=0
```

`scene_bake_check` 的 3064 条里含 solids/hotspots 基线（238/299/379/649/834、10/11/13/12/8），**一条没变** —— 本次只加贴图与浮层，没有动 `data/frames.json`、没有动 `_ref/houses/houses_data.json`、没有动任何几何。

### 3.5 提交前体检

```
ENC_PROBE files=149 bad=0
```

## 4. 自评：地图上「看得懂 / 看不懂」什么

**看得懂**：河道横贯北面、崖把村子圈住（三面）、主路从坝口往南接村庄、房屋是深色方块且随年代增减、南面大片田、地标点（老井/老槐/坝/超市/学校）落位对得上实景。把 5 张并排看，1960–70 年代房屋变密、2026 房屋变少且超市/玩具店/学校出现，这种「村子随时间变形」在 400×300 上是能看出来的。

**看不懂 / 打折扣的**：
1. **9px 中文在 1200×900 上偏小**。整张图约 35 个字形，每个字只有 ~4 个实心像素（其余是抗锯齿），放大到 1920 宽屏会糊。要治只能把字号提到 12–14px 或把名字挪到鼠标悬停提示（那要加交互，超出任务书）。
2. **道路是「块」不是「线」**：`frames.json` 里 a1–a3 的路是 139–153 个 32×64 的 `rect` 拼的，烘焙时逐块填充，边界会有轻微锯齿（12:1 下不明显，4:1 下能看出小台阶）。
3. **没有室内**：室内是另一套视图（`interior-dark` 在做的），地图上只画外观轮廓。
4. **玩家朝向**是「上一次移动增量」推的（HUD 没有喂朝向的接口，任务书要求不许改别的脚本），所以刚开局还没动过时朝向固定朝上，直到第一次移动。

## 5. 踩过的坑（给后来人）

1. **`OS.execute("git", ["show", "HEAD:data/frames.json"])` 在 GDScript 里不可用**：输出被截在 **234244 字节**（那份 frames.json 更大），而且按系统代码页解码 —— UTF-8 中文全变成 GBK 乱码，`JSON.parse_string` 必然 `Parse error`。所以 `minimap_check` 的帧 id 取自烘焙清单 `lab/_minimap_bake.json`（它本身就是从 HEAD 烘出来的），而不是现取 git。
2. **`const MainScene := preload("res://scenes/main.tscn")` 在 `-s` 单测里会炸**：const preload 在**解析期**编译 main.gd，那时 autoload `Aud` 还没注册 → `Compile Error: Identifier not found: Aud`。必须运行时 `load()`（`ending_wire_check.gd:245` 就是这么写的）。同理，**任何脚本都不能把 autoload 当值引用**（`Callable(Aud, ...)` 不行，`Aud.play(...)` 这种成员调用可以）。
3. **控制台是 GBK**：Godot 日志里的中文在 PowerShell 里一律乱码，但日志文件本身是 UTF-8 —— 用 `read` 工具读文件就能拿到正常中文，`Select-String` 只看英文字段。
4. **Pillow 12 的 `Image.getdata()` 已 DeprecationWarning**（14 会移除）；改成有 `get_flattened_data` 就用它，没有就退回 `getdata`。
5. **`OS.execute` 的 output 不按行切**：整份 JSON 会塞进**一个**数组元素里，所以别用 `lines.size()` 判断成败。

## 6. 提交

两笔（`main.gd` 的那 2 行已在 `ef7e475` 里，本次不重复提交）：

1. `77f7592 art(minimap): bake five frame thumbnails` — 22 个文件：10 张 PNG + 10 个 `.import` + `lab/_mk_minimap.py` + `lab/_minimap_bake.json`
2. `feat(hud): draw real minimap, add M-key fullscreen map`（本文档所在的那一笔） — 9 个文件：`scripts/hud.gd`、`scripts/map_view.gd`(+`.uid`)、`scenes/main.tscn`、`_mdtest/minimap_check.gd`(+`.uid`)、`_mdtest/map_view_check.gd`(+`.uid`)、本文档

没有 `git add -A`、没有 push、没有动 `data/frames.json`（烘焙全程只读 `git show HEAD:data/frames.json`）。
两笔都是「先 `git add <白名单>` 再 `git commit`」，没有把别人的改动卷进来（第一笔曾误卷进别人预先 staged 的 6 个文件，已 `git reset --soft` 拆开重提；对方文件内容完好，只是回到未 staged 状态，随后已被各自 agent 自行提交，git status 已无残留）。

MINIMAP_DONE files=31 gates=MINIMAP_CHECK(52/0) MAP_VIEW_CHECK(63/0) HUD_LAYOUT_OK SCENE_BAKE(3064/0) GREYBOX_OK PHASING_OK SORT_OK NPC_OK ASSET_DRAW_OK DIARY_OK EVIDENCE_OK ENDING_WIRE_OK ENC_PROBE(149/bad0)