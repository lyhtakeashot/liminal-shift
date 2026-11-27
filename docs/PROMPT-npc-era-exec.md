# N3 任务书：NPC 分年代独立贴图（2026-11-27 17:50 签发）

> 执行会话：`n3-npc-era`。lead：只验收，不代跑。
> 前置事实：`data/npc.json` 里 **12 条出现**，6 个 id 跨 5 个年代共用一张贴图 ——
> `w1/w2` 横跨 1926/1951/1976，`m1/m2` 横跨 1951/2001，`w3/m3` 只在 2026。
> 一张图当三个年代的衣服穿，是这个游戏最刺眼的时间错误。本任务把它拆开。

## 1. 目标（一句话）

**12 条出现各给一张 32×64 贴图**，配色按该帧年代走；渲染层优先读带帧名的图，读不到再退旧图。

## 2. 交付清单（白名单，别的一律不许动）

| 动作 | 路径 |
|---|---|
| 新建 | `assets/npc/<id>_<frame>.png` × 12（见 §3 表）+ 对应 `.png.import` |
| 新建 | `lab/_npc_era.py`（从 `lab/_npc_hero2.py` 改，别从零写） |
| 改 | `scripts/world_view.gd`（**只有 `_draw_npc` 与 `_npc_tex_cache` 两处**） |
| 新建 | `_mdtest/npc_era_check.gd` |
| 新建 | `docs/FEEDBACK-npc-era-exec.md` |
| 产出 | `lab/_shots/npc_era_12x.png`（12 张 8 倍拼图）、`lab/_shots/era_a1.png`/`era_a3.png`/`era_a4.png`/`era_a5.png` 实机截图 |

**禁改**：`data/frames.json`、`data/npc.json`、`scripts/main.gd`、`scripts/player.gd`、`assets/**` 下除 `assets/npc/` 以外的一切、`docs/**`（反馈文件除外）。**不许 git push，不许 `git add -A`。**

## 3. 十二张图与年代配色

命名 `<id>_<frame>.png`，frame 就是 `data/npc.json` 里的 frame 值。

| # | 文件 | 角色 / 场合 | 主色板（暗→亮，按亮度重映射到衣料） |
|---|---|---|---|
| 1 | `w1_a1_1926.png` | 农妇 · 1926 坝上 | 靛蓝 `(26,34,52) (36,48,72) (54,70,100) (78,96,126)`，头巾灰 `(150,146,136) (176,172,160) (198,194,182)` |
| 2 | `w2_a1_1926.png` | 年轻媳妇 · 1926 | 靛蓝同上 + 白围裙 `(176,172,158) (198,194,182)`，发色黑 `(26,22,24) (44,38,40)` |
| 3 | `w1_a2_1951.png` | 农妇 · 1951 井边 | 靛蓝偏深 `(28,36,54) (44,56,78) (64,78,104)`，头巾灰白，裤黑 `(24,22,20)` |
| 4 | `w2_a2_1951.png` | 年轻媳妇 · 1951 井边 | 灰蓝列宁装 `(70,78,92) (88,96,112) (110,118,136)`，白围裙 |
| 5 | `m1_a2_1951.png` | 壮年男 · 1951 田边 | 军灰 `(74,78,70) (96,98,88) (120,122,110)`，白粗布衬 `(176,172,158)` |
| 6 | `m2_a2_1951.png` | 老汉 · 1951 田边 | 深灰长衫 `(52,52,52) (72,72,70) (94,94,90)`，白发白胡 |
| 7 | `w1_a3_1976.png` | 农妇 · 1976 田边 | 劳动布蓝 `(58,72,96) (74,88,110) (96,110,132)`，补丁 `(110,92,64)` |
| 8 | `w2_a3_1976.png` | 年轻媳妇 · 1976 | 劳动布蓝 + 的确良白围裙 `(196,196,186) (214,214,204)` |
| 9 | `m1_a4_2001.png` | 壮年男 · 2001 超市 | 蓝涤纶夹克 `(44,56,86) (62,76,110)`，灰毛衣 `(104,102,96) (128,126,118)` |
| 10 | `m2_a4_2001.png` | 老汉 · 2001 超市 | 深灰中山装 `(46,46,50) (66,66,70) (88,88,92)`，白发白胡 |
| 11 | `w3_a5_2026.png` | 老妇 · 2026 路口 | 深灰开衫 `(62,62,66) (84,84,88) (108,108,112)`，白发 |
| 12 | `m3_a5_2026.png` | 老汉 · 2026 路口 | 墨绿夹克 `(52,68,56) (74,94,78)`，草帽 |

**体形沿用现有一人一套**（别改）：w1 窄肩 0.94/略矮；w2 最瘦 0.90/0.88；m1 宽肩 1.14/1.08；m2 驼背 hunch 1.6/矮 0.95；w3 矮 0.95/微驼；m3 矮壮 1.06/矮 0.97。

**道具按年代**：
- 1926/1951/1976 女：头巾（w1）/ 盘髻 + 白围裙（w2）
- 1951 男：m1 无帽、m2 白胡 + 手杖
- 2001 男：m1 无帽、m2 白胡（**去掉手杖**，2001 该能走）
- 2026：w3 无道具、m3 草帽

## 4. 渲染层改动（只有这两处）

`scripts/world_view.gd`：

```gdscript
# 缓存 key 必须带帧名，否则 a1 的 w1 会被 a3 的 w1 顶掉
var fid := String(frame.id) if frame != null else ""
var key := nid + "@" + fid
var path := "res://assets/npc/%s_%s.png" % [nid, fid]
if not ResourceLoader.exists(path):
    path = "res://assets/npc/%s.png" % nid      # 兜底：旧图
```

`frame` 是 `world_view.gd:80` 的 `var frame: FrameData`，`FrameData.id` 在 `scripts/frame_data.gd:18`。

**放不开的写法**（会红）：`frame.id` 为空串时拼出 `<id>_.png`，必须先判空（上面已判）。

## 5. 门禁（缺一条即打回）

| 编号 | 断言 |
|---|---|
| E1 | 12 张 `assets/npc/<id>_<frame>.png` 全部存在，尺寸 **32×64**，RGBA 透明底，不透明像素 ≥ 700 |
| E2 | `npc_era_check.gd`：切到 5 帧，每帧断言 `_draw_npc` 实际命中的路径**含该帧 id**；且 12 条出现**无一条**回退到旧 `<id>.png` |
| E3 | 缓存不串：同一次运行里 `w1@a1_1926` 与 `w1@a3_1976` 取到的 Texture2D **不是同一对象**（`get_instance_id()` 不同） |
| E4 | 主色不越年代：1926/1951/1976/2001 四档贴图的**不透明像素平均饱和度 ≤ 0.30**、平均明度 ≤ 0.50；2026 两档不设上限 |
| E5 | 六套回归全绿：`npc_check` / `sort_check` / `asset_draw_check` / `scene_bake_check`(checks=3046) / `phasing_check`(fails=0 warns=0) / `interior_check`(ALL PASS) |
| E6 | greybox 基线**逐位不变**：`solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、`standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`UNEXPLAINED_BLOCKS=0` |
| E7 | 实机截图 4 张（a1_1926 / a3_1976 / a4_2001 / a5_2026），人在地标 3 格内、与主角同屏、不遮挡 |

## 6. 跑法（本机唯一可用姿势）

```powershell
$g='D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe'
cmd /c "`"$g`" --headless --path . -s res://_mdtest/npc_era_check.gd > lab\_out_era.txt 2>&1"
Get-Content lab\_out_era.txt -Encoding UTF8
# 改过 PNG 之后**必须**重导，否则游戏读旧贴图（今天踩过）：
cmd /c "`"$g`" --headless --path . --import > lab\_out_import.txt 2>&1"
# 截图要去掉 --headless（会开窗口）
cmd /c "`"$g`" --path . -s res://lab/_npc_shot3.gd > lab\_out_shot.txt 2>&1"
```

- 控制台是 GBK：只 grep 英文关键字（`fails=` / `DONE` / `PASS`）。
- `user://logs` 打不开、`Failed to read the root certificate store` 都是沙箱噪声，不是错。
- 别用 `Get-Content -Raw | ConvertFrom-Json` 读 `data/frames.json`（GBK 解码会炸），用 python 或 `read` 工具。

## 7. 交付时在 `docs/FEEDBACK-npc-era-exec.md` 里写

1. 12 张的主色实测值（python 统计，别口述）；
2. E1–E7 每条的实测输出（原文，不要「已通过」四个字）；
3. 改 `world_view.gd` 的 diff 上下文（`git diff --stat` + 关键 6 行）；
4. 你判断「不像那个年代」的地方，逐条列出 —— 不要美化。