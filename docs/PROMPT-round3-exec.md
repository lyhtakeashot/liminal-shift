# ROUND-3 任务书：镜头手感 / 院门可达 / 像素精度

签发：lead，2026-11-30 16:00
背景：用户（m08964）实测后提了 6 条，本文件是其中三条的执行规格。**先读 §0 纪律，再看自己那一节。**

---

## §0 通用纪律（三条线都适用）

1. **只改自己那节白名单内的文件**。白名单外一律当一个字节都不许动；确实必须动，停下来写进 `docs/FEEDBACK-<你的名字>.md` 并给 lead 发消息。
2. **不许 push**。只在本地提交；一条提交一条命令：`git add <路径>` 然后 `git commit -m "..." -- <路径>`。
   禁止 `commit -a` / `--amend` / `reset` / `rebase` / `stash` / `checkout --` / `restore`。
   还原被改坏的文件只能用：`cmd /c "git show HEAD:<path> > <path>"`（PowerShell 的 `>` 写 UTF-16，会把文件毁成二进制）。
3. **改文件只用 `edit` 工具**，禁止 `(Get-Content -Raw) -replace ... | Set-Content`（会按 ANSI 重写，中文全变 `?`）。改完跑 `python lab/_enc_probe.py`，必须 `bad=0`。
4. **跑 Godot 只有一种姿势**（`& godot` 和 `Start-Process -RedirectStandardOutput` 在本机都不可用）：
   ```
   cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/<名字>.gd > lab\_out_<名字>.txt 2>&1"
   ```
   然后 `Get-Content lab\_out_<名字>.txt | Select-String "…_DONE"`。控制台是 GBK，**只 grep 英文关键字**。
5. 新增 `.gd` 必须同时 `git add` 它的 `.uid`。
6. 验收看**数字**，不看自述：每次改完把所有你自己的门禁 + 六套公共回归重跑一遍，把末行贴进反馈文件。

公共回归（六套，改动后必须全绿，除非该节另有说明）：
```
greybox_check    REACH_OK=true  UNEXPLAINED_BLOCKS=0
scene_bake_check SCENE_BAKE_CHECK_DONE fails=0 checks=3064
phasing_check    PHASING_CHECK_DONE fails=0 warns=0
npc_check / sort_check / asset_draw_check  fails=0
door_walk_check  DOOR_WALK_DONE fails=0 checks=68 doors=103
```
当前基线（2026-11-30 15:00，改任何东西之前先记下来）：
`standable=9665  to_a5=8237  blocked_at_step=[145,118,768,397]  band 240/240`
`solids=[626,687,721,1021,1206]`

---

## §A 镜头（agent: `cam-feel`）

用户原话：「镜头偏移的速度不符合人的感官，要不考虑使用 delta，来让镜头偏移速度先快后慢，符合直觉一点，时长也有点短，改成 0.6s」「在房屋外侧的四个角，明明没有进入房子，为什么会触发镜头偏移？这点应该是测试的时候没测到的 bug」。

### A1 时长与曲线
- 进时间轴、出时间轴的镜头平移**都用 0.6s**（现在是 `AXIS_IN_SEC=0.25` / `AXIS_OUT_SEC=0.45`）。
- 推进必须**按 delta 累加**（`_t += delta / DURATION`），不要写死帧数。
- 曲线改成**先快后慢**：`e = 1.0 - pow(1.0 - t, 3.0)`（ease-out cubic），插值 `lerp(from, to, e)`。
  落地前在 `lab/_shots/` 出三张对照图（t=0.15 / 0.3 / 0.6 时的位移比例），写进反馈，方便我判断"是不是太快"。
- 常量进 `scripts/camera_rig.gd` 顶部，命名 `AXIS_SEC := 0.6`（进出同一个值）+ `AXIS_EASE_POW := 3.0`。

### A2 屋外四角误判（真 bug，必须先定位再改）
- 现象：站在房屋**外侧四个角**（没进屋）时镜头也按"室内"处理。
- 已知代码位置：
  - `scripts/world_view.gd:1381 _player_inside()` 判据是「玩家坐标落在某条 `wings` 矩形里」；
  - `scripts/world_view.gd:1625 refresh_interior()` 用它决定 `interior_house`；
  - `scripts/world_view.gd:1655` 附近注释明写「只有目标真的变了才重启转场」——**不要每帧重启**；
  - 相机侧夹取用 `interior_lot_rect()`（lot 包围盒）。
- **先写探针再动手**：`lab/_interior_ring_probe.gd`，对 5 帧 × 22 栋，沿 `wings` 每条矩形外沿**往外 1 格**逐 8px 采点，打印 `is_interior()==true` 的点数与具体坐标。没有这张表不许改代码。
- 修法方向（按这个口径做判定）：室内 = **玩家所在格属于这栋房的室内格或门洞格**，用 `HouseShape.grid_of()` 的分类（`'#'` 墙 / `'.'` 室内 / `'D'` 房门 / `'G'` 院门）现算，而不是「落在 wings 包围盒里」。四角处覆盖着两条 wings 矩形的交叠，但那些格是墙——应当返回 false。
- 院子（四合院内部的空地）算不算室内：**算**（用户 m07862 的口径是"这一栋独立地图"）。所以 `'.'` 格一律算室内，包括天井。
- 不许改：`solid_rects()`、`frames.json`、`houses_data.json`、H2/H3 按键吞键逻辑。

### A3 门禁
- 保留并全绿：`camera_axis_check`（T1–T8，注意 T1/T4 的时长断言要跟着改成 0.6s）、`camera_check`、`interior_dark_check`（窗口模式）、`interior_frame_switch_check`、`interior_check`。
- **新增** `_mdtest/interior_ring_check.gd`：把 A2 探针的结论固化成断言——对 5 帧 × 22 栋的四角外侧采样点（每栋 8 个：四角各 2 个），`is_interior()` 必须为 false；同时抽查每栋天井中心格必须为 true（四合院）。
- 反馈文件：`docs/FEEDBACK-cam-feel.md`（探针表 + 改前改后 + 三张对照图路径）。

---

## §B 院门可达（agent: `yard-gate`）

用户原话：「四合院没有可以进入的路，门好像都被封上了」。

### B1 已核到的事实（别推翻，先验证一遍）
- `shen_a5`（2026）：`gate=[]`、`doors=[]` —— **字面上没有任何入口**。
- `shen_a4`（2001）：`gate=[[29,33]]`，另有 12 个 doors；`shen_a2/shen_a3` 各有 gate 与 doors。
- `shen_a1`（1926）：`gate=[[6,10]]`，doors 三个。
- 现有 `_mdtest/door_walk_check.gd` 只覆盖 `doors`（68 项 / 103 门），**不覆盖 gate**，也不验证"从院外能不能走到院内"。

### B2 要交付什么
1. 新建 `_mdtest/yard_entry_check.gd`：对 5 帧 × 22 栋，从 `lot` 外 1 格的可站格出发，在**格图**上 BFS（用 `FrameData.is_free` + `Timeline.furniture_free`），必须能到达：
   - 该栋的 `gate` 格（若有）；
   - 至少一个 `'D'` 门洞格；
   - 至少一个室内 `'.'` 格。
   判定用**玩家真实碰撞口径**（`CHAR_RADIUS=11` 的 22×22 方框），不是格心点。走不通就打印阻断坐标与阻断原因（墙/家具/门洞宽度）。
2. 修数据让它通：只许改 `_ref/houses/houses_data.json`（补 `gate` / 补 `doors` / 挪挡门家具的位置 `rect`），**不许**改 `scripts/**`、不许改 `data/frames.json`、不许放宽容差、不许加"门洞附近豁免"这类特判（上一轮 `DOOR_SLACK` 就是被用户否掉的做法）。
3. `shen_a5` 是 2026 年的废弃大院：用户要的是"能进去"，所以给它补一个能进的入口（`gate` 或 `doors` 二选一，按 2001 版 `shen_a4` 的门位复用最省事，但**不要**照抄被 `demolished` 吃掉的格）。
4. 改完必须重烘受影响的帧并补跑：`scene_bake_check`、`greybox_check`、`door_walk_check`、`furniture_solid_check`、`tile_wire_check`（窗口模式）。
   基线变化**只允许**出现在你认为该变的量上，且必须在反馈里逐项解释（例如补了门洞 ⇒ `standable` 会增加，写清楚增加了几格、在哪）。
5. 出 3 张实机截图：`lab/_shots/yard_shen_a4_gate.png`、`yard_shen_a5_new_gate.png`、`yard_shen_a2_gate.png`（人站在院门内外两侧各一张更好）。

### B3 白名单
`_ref/houses/houses_data.json`、`_mdtest/yard_entry_check.gd`(+.uid)、`docs/FEEDBACK-yard-gate.md`、`scenes/world/*.tscn`（仅重烘产物）、`assets/village/**`（仅当重烘必须出新图，能不出就不出）。

---

## §C 像素精度（agent: `px-audit`）

用户原话：「家具美术和房屋整体美术，感觉没有按照我们规定的精度做，特别是磨坊，有的家具竟然出现了纯粹的矢量直线（斜线）。应该是约束不严格的缘故」。

### C1 判据
项目铁律：**1 格 = 32px，所有美术必须落在 32 网格上，像素画不允许矢量感**。定义可机检的三条：

1. **反锯齿**：任何像素颜色若不属于该图的主色板（容差 ±10），判违规。像素画里不该出现"过渡色"。
2. **斜线台阶**：一条 1px 宽的连线，如果连续超过 2px 是 45° 直连（每步同时 x+1 和 y+1），判违规；正确做法是阶梯（直 1~2px 再换向）。
3. **非整数格**：贴图宽高必须是 32 的整数倍（`props2` 允许 `w*32 × (h*32+32)` 的既有约定），描边必须 1px、颜色统一。

### C2 交付
1. 写检查器 `lab/_pxaudit.py`，对下列范围逐张报告：`assets/village/props2/**`（144 张）、`assets/village/props/*.png`、`assets/village/scene/*.png`（房屋外壳 `_gen_shells.py` 的产物）、`assets/npc/*.png`、`assets/player/hero_sheet_64.png`。输出违规张数、每张的违规像素坐标前 10 个、以及按"违规像素数"排序的 Top 20。
2. 修**最严重的**（违规像素占比 > 0.5% 或肉眼可见斜线的），修法是把斜线改成阶梯 + 去掉过渡色；**不改尺寸、不改 short 名、不改 manifest**。
3. 重点点名：磨坊（mill）里出现斜线的家具 —— 逐张找出来（`props2` 里与磨坊家具同名的件），修完出 `lab/_shots/_px_before_after.png`（放大 6 倍的对比条）。
4. 房屋外壳图（`assets/village/scene/*_base.png` 之类）如果确实带平滑斜线（屋顶斜面），**先报告不要改**——那可能是刻意的准 3D 表现，由 lead 拍板。

### C3 门禁
- `lab/_pxaudit.py` 的输出里，`props2` 违规张数必须降到 0 或给出逐张豁免理由。
- 重跑：`asset_draw_check`、`furn_check`、`tile_wire_check`（窗口模式）、`scene_bake_check`、`interior_check`。
- 白名单：`assets/village/props2/**`、`assets/village/props/**`（只许改像素，不许增删文件）、`lab/_pxaudit.py`、`lab/_shots/*`、`docs/FEEDBACK-px-audit.md`。
- **禁区**：`scripts/**`、`_mdtest/**`（本轮不许动门禁）、`_ref/art/**`（manifest）、`assets/village/scene/**`（先只报告）。

---

## §D 反模式（上一轮踩过的，别再踩）

- 用"扩宽容差/给门洞开口子"解决走不进去 —— 用户已明确否掉。
- 只跑测试不看画面 —— 每一条改动都要有截图或像素统计作为证据。
- 一次提交卷走别人的文件 —— 一条提交一条 `git add <路径>`。
- 报告写"应该/大概/可能" —— 写数字。