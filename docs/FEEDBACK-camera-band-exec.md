# 相机字幕带遮挡 — 执行反馈（r1-camera / 2026-11-27）

任务书：`docs/PROMPT-camera-band-exec.md`（唯一规格）。
目标：**任何一帧、任何可达位置，玩家身体的任何一个像素都不进入屏幕 y ≥ 字幕框上沿的区域。**

结论：**达成**，且不动地图尺寸、不加黑边。改动只有 1 个既有文件 + 1 个新检查脚本。

| 文件 | 变化 |
|---|---|
| `scripts/camera_rig.gd` | +91 / −2（新增字幕带下界约束 + 露边补画） |
| `_mdtest/camera_band_check.gd` | 新建，489 行，headless / 开窗口双模式 |
| `docs/FEEDBACK-camera-band-exec.md` | 本文件 |

截图（`lab/_shots/`，不入库）：`band_south_a1_1926.png`、`band_south_a2_1951.png`、`band_south_a3_1976.png`、`band_south_a4_2001.png`、`band_south_a5_2026.png`，另加一张对照 `band_south_a5_2026_with_band.png`（最坏 3 行字幕框**真实亮着**时的同机位）。

---

## 1. 方案（一句话）

`offset.y` 在原夹取之后再加一条下界 `ceil(target_pos.y + FOOT_Y - SAFE_BOTTOM)`，**优先级高于「相机不超出地图」**；相机滑出南沿露出的那条，由 `camera_rig._draw()` 用当前帧的 `ground` 底色 + 地面瓦片（与 `world_view` 同原点同相位 32px 平铺）续上。

### 为什么必须露边（不是选择，是算术）

- 世界 `4800×3600`，视口 `1280×720` ⇒ 旧 `max_off.y = 2880`。
- A1 南半部（y=1888..3552）全是 `solid=false` 田块，`scripts/timeline.gd:163-164` 的边界是 `r..ws-r` ⇒ **最南可站 y = 3586**，脚底 = `y + 14` = 3600。
- 旧行为：脚底屏幕 y = `3586 + 14 - 2880` = **720**，正好压在字幕带上（就是 bug 现场）。
- 要脚底 ≤ 512，就得 `offset.y = 3586 + 14 - 512 = 3088`，比 `max_off.y` 多 **208px** ⇒ **屏幕上必然多出 208px「地图之外」**。
- 在不改 world / 视口 / HUD / solid 的前提下，这 208px 只有三种画法：黑边（任务书禁止）、纯色（会看出断层）、**续地图底色 + 地面瓦片（本方案）**。

### 字幕上沿取 516，不是任务书 §5 的 547~680

任务书那段是估的（≈2 行）。我按 `scripts/hud.gd:262-275 _wrap` 的判据，把 `data/frames.json` 里**全部 54 条**检视文字（含 clue 家具自动生成的）逐字重算了一遍：

```
BAND_TOP_MEASURED=516  (最坏 3 行, a5_2026 / 文件柜)
BAND_LINES_HIST={ 1: 47, 2: 6, 3: 1 }
```

`hud.gd:213-235`：`y = 720 - 68 - (58 + 26*行数)` ⇒ 1 行 568 / 2 行 542 / **3 行 516** / 4 行 490。取最坏 **516**，再留任务书要求的 4px ⇒ `SAFE_BOTTOM = 512`。

`BAND_TOP` 是**实测快照不是魔法数**：检查脚本用 `C1_BAND_CONST_NOT_OPTIMISTIC` / `C1_BAND_CONST_MATCHES` 两条断言把它钉在当前文案上 —— 以后谁把检视文字写长到 4 行，检查立刻红，提示改常量。

### 像素对齐的坑

`_apply()` 用 `position = -offset.floor()`，`floor` 会把有效偏移吃掉不到 1px，脚底就会以不到 1px 的量越线。所以约束用 `ceilf` 而不是 `floorf`/`roundf`（`C1_SOUTH_*` 实测差值 `+0`）。

---

## 2. 验收 C1–C5（实测原文）

复现：
```
cmd /c lab\_run_band.cmd          :: headless，32 条断言
cmd /c lab\_run_band_shots.cmd    :: 开窗口，77 条断言 + 5 张图
cmd /c lab\_run_one.cmd greybox_check
```

### C1 最南可站点：任何一帧、任何可达位置，身体不进口字幕带 —— **PASS**

每帧 1px 扫最南可站行（`n=4773` 个可站点），并让它从北、从南两侧各收敛 300 帧取终值：

```
WORLD=4800x3600 VIEW=1280x720 MAX_OFF=3520,2880
CAMERA_BAND_TOP=516 CAMERA_SAFE_BOTTOM=512 FOOT_OFFSET=+14
FRAME[0] a1_1926 south_row_y=3586 free_x=14..4786 n=4773 settled_offset=0,3088 screen_bottom=512 limit=512 reveal_px=208
PASS C1_SOUTH_a1_1926  脚底屏幕 y=512 必须 <= 512（差 +0）
PASS C1_CONVERGE_a1_1926  从南向北收敛 3088.000 vs 从北向南 3088.000
（a2_1951 / a3_1976 / a4_2001 / a5_2026 四帧逐字相同，全部 PASS）
GRID_STANDABLE=73254 worst_screen_bottom=512 min_offset=0,0
PASS C1_ALL_STANDABLE  越界样本=[]
PASS C1_BAND_CONST_NOT_OPTIMISTIC  SAFE_BOTTOM=512 必须 <= 上沿-4=512
PASS C1_BAND_CONST_MATCHES  常量 516 vs 实测 516（文案变了要同步常量）
```

`GRID_STANDABLE=73254` 是 32px 网格上全部可站点（5 帧并集）逐个解析算出的屏幕脚底 y，`worst_screen_bottom=512`，越界样本 0 条。

### C2 北/东/西边界行为不变、无负偏移 —— **PASS**

约束不该生效的地方，必须与旧实现 `(p - VIEW*0.5).clamp(0, max_off)` **逐点等值**：

```
C2 NORTH            p=2400,14   legacy=1760,0    settled=1760,0    constraint_active=false
C2 WEST             p=14,1800   legacy=0,1440    settled=0,1440    constraint_active=false
C2 EAST             p=4786,1800 legacy=3520,1440 settled=3520,1440 constraint_active=false
C2 CENTER           p=2400,1800 legacy=1760,1440 settled=1760,1440 constraint_active=false
C2 NORTH_EDGE_SECOND p=4786,14  legacy=3520,0    settled=3520,0    constraint_active=false
C2 SOUTH_MID        p=2400,3586 legacy=1760,2880 settled=1760,3088 min_y=3088 constraint_active=true
C2_SWEEP legacy_eq=1026 constraint_active=76 drift=0
PASS C2_NO_NEGATIVE_OFFSET  min_offset=0,0
PASS C2_SWEEP_NO_DRIFT  same=1026 active=76 drift=0
```

`C2_SWEEP` 是 1102 个探针点的全图扫描：**1026 点与旧实现逐位相同**，76 点（全在南沿 208px 带内）被新约束抬高，**drift=0**（没有一个是「边滑边飘」）。

### C3 5 张窗口截图 + 像素断言 —— **PASS**（77 条全绿）

```
PASS C3_SAVE_a1_1926  res://lab/_shots/band_south_a1_1926.png (1280x720)
PASS C3_a1_1926_BODY_ABOVE_BAND  身体下沿=512 <= 512
PASS C3_a1_1926_NO_BLACK_EDGE  露边区亮度 <0.10 的采样点=0/1015（清屏色 (0.3,0.3,0.3,1.0)）
PASS C3_a1_1926_BACKDROP_IS_GROUND  离色板 >0.12 的采样点=0/696 (worst=0.000)
PASS C3_a1_1926_SEAM_INVISIBLE  接缝均值差=0.0121 (<0.02 视为看不出)
PASS C3_a1_1926_PLAYER_DRAWN  身体框内非地面像素=1092/2048
PASS C3_a1_1926_UNDER_FEET_NOT_BLACK  脚下（含影子）最暗亮度=0.288（清屏色亮度 0.3，纯黑=0）
PASS C3_a1_1926_FEET_ON_GROUND  脚两侧 20~44px 与地面瓦片色差 worst=0.000
```

四类硬断言，5 帧逐帧同构（a2 `darkest_luma=0.266`、a3 `0.249`、a4 `0.251`、a5 `0.303`；接缝 mean 0.0109~0.0143）：

1. **无黑边**：露边区 1015 个采样点里「亮度 <0.10」的 **0 个**（清屏色亮度 0.3，纯黑 0）；
2. **露边就是地面**：696 个采样点与当前帧地面色板的最大偏差 **0.000**（色板 = 该帧 `ground_*.png` 的 6 色）；
3. **接缝看不见**：接缝上下 ±1px 的平均差 0.011~0.014（阈值 0.02），最大 0.98~1.29（同色板内的瓦片像素抖动，不是断层）；
4. **人在地面上**：身体框内非地面像素 876~1240 / 2048（人真的画出来了）；脚两侧 20~44px 与地面瓦片色差 `worst=0.000`（没有悬空、没有黑底）。

我另外人工看了 5 张原图 + 1 张「字幕框亮着」的对照图（`band_south_a5_2026_with_band.png`，取的是最坏 3 行「文件柜」）：人是完整的、脚踩在地面纹路上、面板上沿贴着脚底且**没有压到任何一个身体像素**，画面底部没有黑带。

### C4 回归 —— **全绿**

```
SORT_CHECK_DONE fails=0
NPC_CHECK_DONE fails=0
ASSET_DRAW_CHECK_DONE fails=0
PHASING_CHECK_DONE fails=0 warns=0
SCENE_BAKE_CHECK_DONE fails=0 checks=3046
interior_check RESULT: ALL PASS
HUD_CHECK_DONE fails=0
EVIDENCE_CHECK_DONE fails=0
TILE_WIRE_CHECK_DONE fails=0 gaps=0 checks=16
CAMERA_CHECK_DONE fails=0        ← 8 条 PASS（含「小地图镜头锁死 (0,0)」）
display_check: CONTENT_SCALE_MODE=1 / ASPECT=1 / SIZE=(1280,720) / 纹理过滤=0 / STRETCH_SCALE_MODE=0
```

`a4_rebuild_check` 是 **8 条 FAIL，但属既有必红、与本线无关**：该脚本 `grep camera` **零命中**（我本轮也复核过），它红的是 `a4_2001 shapes=26（实际 19）`、`山 polygon 7 座（实际 0）`、`cover(A5⊆A4)=70.2%`、`A4↔A5 双向触发格数 143/1201` —— 全是 A4 帧内容，对应 docs 里「只做 A5、A4↔A5 同址暂时断」的既有拍板。

### C5 greybox 可达性数字逐位不变 —— **PASS（逐位核对过）**

`camera_rig.gd` 不被 `greybox_check` 引用，可达性是构造性的「与相机无关」；实跑也对上了任务书 §5：

```
FRAME[0] a1_1926 year=1926 solids=238 hotspots=10
FRAME[1] a2_1951 year=1951 solids=299 hotspots=11
FRAME[2] a3_1976 year=1976 solids=379 hotspots=13
FRAME[3] a4_2001 year=2001 solids=649 hotspots=12
FRAME[4] a5_2026 year=2026 solids=834 hotspots=8
REACH_MAP={ "standable": 15101, "to_a5": 13613, "blocked_at_step": [145, 155, 793, 395], "band_total": 288, "band_full": 288, "band_ratio": "100%", "ratio": "90%" }
UNEXPLAINED_BLOCKS=0
REACH_OK=true (期望 true：卡点全部可解释)
WALL_STOP_Y=880.0 (磨坊南墙前，期望 864~880)
TIME_FWD_REACHED=[1, 2, 3, 4] (期望 [1,2,3,4])
A1_WELL_FREE=false
WORLD_OK=true / START_OK=true / HOTSPOTS_OK=true
```

> 记一笔：我上下文里存着一组旧基线（`solids=812/897`、`to_a5=12554`、`blocked_at_step=[145,155,2150,97]`），**与任务书和本次实跑都不一致**。那组数字是 A5 重排之前的，已过期；本次一律以实跑为准，且与任务书 §5 **逐位相同**。

---

## 3. 已知局限 / 隐患（要接手的人看这里）

1. **世界高 ≤ 视口高时不解这条约束**（`camera_rig.gd:95` 的 `if max_off.y > 0.0`）。理由：那时 `max_off.y == 0`，整幅地图一屏尽收，而 `_mdtest/camera_check.gd:36-39` 把「小地图锁死 `offset=(0,0)` / `position=(0,0)`」写成了两行断言（夹具点 `(1200,640)`，`max_off.y=0` 时本应恒为 0，但字幕带约束会要求 `ceil(640+14-512)=142`，于是红），该文件不在我的白名单里、我没改它。真实关卡世界恒为 4800×3600，永远走正常分支。**若要去掉这个守卫**：把夹具点换成 `(640,360)`（`ceil(360+14-512) = -138 < 0`，约束不生效，断言意图「小地图镜头不动」完全不变），再删 `if` —— 这一步算术上成立，但我没实跑（文件不在白名单）。
2. **`BAND_TOP=516` 是文案快照**。谁把检视文字写到 4 行（上沿 490），`C1_BAND_CONST_MATCHES` 会红并告诉你新值；照着改常量即可。**hearsay 旁白框**（`scripts/hearsay.gd:40 BOTTOM_GAP=40`、`:288 box_h = PAD_Y*2 + LINE_H*n`）要 ≥ 6 行才顶到 488 以上，而 `data/frames.json` 的 hearsay 数组目前是空的 ⇒ 现实不触发，但**这条不在本线的保护范围内**（相机不知道旁白框存在）。
3. **相机读了兄弟节点的数据**：`_sync_backdrop()` 通过 `get_node_or_null("WorldView")` + `get("frame")` / `get("year_tint")` 取值（只读、带 `Variant`/`is` 类型保护、取不到就退回暗色）。这是明知耦合 —— `world_view.gd` 正在另一个会话里改，**只要它保留 `frame` / `year_tint` 这两个公开变量名，本线就不用动**；若被改名，露边会退回纯暗色（不崩、不黑边，但会看出断层）。
4. **影子会被面板压住一点点**：`player.gd:103` 的脚下影子半径 12.6、中心在脚底下 ~10px，下缘到屏幕 y≈534，被字幕带盖住约 18px。它是不透明度很低的黑色椭圆，压在面板上完全看不出来；**身体本体（下沿 512）一个像素都不进**。如果以后要求「影子也不能进」，把 `SAFE_BOTTOM` 再减 22 即可（露边会从 208px 变成 230px）。
5. **只在 1280×720 成立**：`VIEWPORT` / `BAND_TOP` 都按 1280×720 写死。`C3_VIEWPORT_*` 断言会先验画面正好 1280×720；换分辨率要同时改 `hud.gd` 的 UI 缩放与这里两个常量。