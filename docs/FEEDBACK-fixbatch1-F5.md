# F5 · 走在不同材质上脚步音不同（执行反馈）

- 执行：2026-11-27 · 任务：「走在不同的材质上音频没有任何差异这点需要调整」（用户原话 m03403）
- 基线 HEAD：`9c50f6e`（F1 开始界面 + 存档）
- 结论：**三档脚步（草 / 路 / 田）已接线，S1/S2 自检 fails=0，六套回归全绿，greybox 基线一位不差**
- 白名单内改动：`scripts/main.gd`、`scripts/audio.gd`、`assets/audio/steps/**`（新建，含 3 个 `.import`）、`lab/_mk_steps.py`（新建）、`_mdtest/footstep_check.gd`（新建）、本文件
- 没碰：`data/frames.json`（只读）、`scripts/world_view.gd`、`scripts/hearsay.gd`、`assets/audio/voice/**`

---

## 1. 判材质规则

判类函数住在 **autoload「Aud」** 上（`scripts/audio.gd:156-235`），不是 `main.gd` 里的 static：

| 入口 | 签名 | 用途 |
|---|---|---|
| `footstep_material` | `func footstep_material(shapes: Array, at: Vector2) -> String` | 返回 `"grass"` / `"path"` / `"field"` |
| `footstep_key` | `func footstep_key(shapes: Array, at: Vector2) -> String` | 返回 SFX key（`step_grass` …） |
| `STEP_MATERIALS` | `const STEP_MATERIALS := {"grass": "step_grass", "path": "step_path", "field": "step_field"}` | 材质 → 素材 |

**为什么放 `audio.gd` 而不是 `main.gd` 的 static**：`main.gd` 第一行就 `extends Node` 且到处引用 autoload 全局名 `Aud`，
`-s` 单测在 autoload 注册之前 preload 它会直接 `Compile Error: Identifier not found: Aud`（这条约束
`docs/FEEDBACK-audio-wire-exec.md` §5.1 已经踩过一次）。`audio.gd` 自身不写 `Aud`，又挂在 `/root` 上，
用 `root.get_node("Aud").footstep_material(...)` 就能测——和 main.gd 的运行时调用路径完全同一条。

判定顺序 **路 > 田 > 草**，三类的口径与 `scripts/world_view.gd:230-261` 的**画法**严格对齐
（判类口径一旦和画法不一致，就会出现「看着是路、听着是草」）：

| 材质 | 数据条件（`data/frames.json` 的 shape dict） | 每帧实际命中数 |
|---|---|---|
| 路 `path` | `type=="rect"` 且（`road:true` 或 `label=="路"`）→ rect 内判；或 `type=="polygon"` 且 `label=="路"` → polygon 内判 | a1 218 / a2 222 / a3 208 / a4 5 / a5 5 |
| 田 `field` | `type=="rect"` 且 **无 label、无 road、solid=false** → rect 内判（`world_view.gd:251-261` 正是按这个条件贴田瓦片） | a1 11 / a3 6 / a4·a5 各 1（大田） |
| 草 `grass` | 以上都不命中（含 a4/a5 环道内那个 `label=="岛"` 的多边形、河坝、房前空地） | 兜底 |

三处**容易写错**的地方，这里都按数据实际形态处理了：

1. **A4/A5 的路是 polygon，不是 rect**。任务书写「A4/A5 主路/环道是 label 含「路」且 solid:false 的 polygon」——
   实测更细：a4/a5 是 `2 个 road:true 的 rect`（`[0,1600,1744,128]`、`[2352,1600,2448,128]`）
   ＋ `3 个 label=="路" 的 polygon`（两条竖车道 x=1984..2112、一个 68 点的**环道环**）。两者都要认。
2. **环道是个「外圈 + 内孔」的多边形**，所以必须用**奇偶规则**（`_in_polygon`，向右射线数交叉边），
   只测 bbox 会把内岛判成路（内岛 bbox 就在环道 bbox 里）。`_mdtest/footstep_check.gd` 里
   `a5 (2048,1664)`（岛心）和 `(2100,1690)`（岛边）两条用例就是钉这个的。
3. **任务书说的「田 的 polygon」在数据里不存在**：frames.json 里**没有** `label=="田"` 的 shape，也没有 `kind` 字段；
   田就是「无 label、非 road、`solid:false` 的 rect」。这不是我改的口径，是 `world_view.gd` 一直在用的口径。

优先级为什么是「路 > 田」：A1 有 218 个 32×64 的路块与田块边界相邻，路块压在田上时应当响路。
「田 > 草」没争议。

⚠️ 已知不入档：`label=="路标"` 的 4 个 rect（路牌）不算路——它们是立牌不是路面，落在上面响草地。

## 2. 三个 WAV（`lab/_mk_steps.py` 从零合成）

跑法：`python lab/_mk_steps.py`（只算指标）/ `python lab/_mk_steps.py --write`（落盘）。
固定 seed（grass=1926 / path=1951 / field=2026），重跑**逐样本一致**；不引任何外部素材。
全部 22050Hz / 单声道 / 16bit PCM，先归一化到峰值 0.6、再套首尾各 3ms 线性淡入淡出（`lab/_mk_steps.py:101-109`）。

合成参数（照着能重做）：

| key | 时长 | 怎么合成的 |
|---|---|---|
| `step_grass` | 90ms | 两层一阶低通（900Hz → 550Hz）的噪声，包络 attack 4ms / tau 30ms（闷、只有「沙」） |
| `step_path` | 60ms | 一阶高通 1400Hz 噪声 + 3.2kHz 阻尼正弦（tau 5ms）当点击 + 高通(3000→2500) 嘶声×0.5，attack 1.5ms / tau 13ms（亮、脆） |
| `step_field` | 110ms | 带通噪声（LP1600 → HP180）+ 85Hz 阻尼正弦（tau 38ms）当「陷进土里」那一下，attack 3ms / tau 45ms |

### 2.1 实测（`lab/_mk_steps.py` 自检输出，逐字）

```
KEY          dur_ms  frames  peak   rms     centroid  low%  mid%  high%  zcr
step_grass     90.0    1984  0.600  0.0966   1424.2  75.2  23.1    1.7  0.059
step_path      60.0    1323  0.600  0.0735   6278.0   0.2   5.6   94.1  0.562
step_field    110.0    2426  0.600  0.0947   3851.1  41.2  27.8   31.1  0.235
CENTROID_GAP grass=1424 field=3851 path=6278
STEPS_OK
```

（`low` = <500Hz、`mid` = 500–2000Hz、`high` = ≥2000Hz 的能量占比；`zcr` = 过零率。）

**三档是靠频谱拉开的，不是靠音量**（三条 rms 只差 2.4dB，质心差 4854Hz）：

- 草 → 田：1424Hz → 3851Hz（+2427Hz）
- 田 → 路：3851Hz → 6278Hz（+2427Hz）
- 草 → 路：**+4854Hz，高频占比 1.7% → 94.1%，过零率 0.059 → 0.562**

自检的硬断言（`STEPS_FAIL` 会列出来）：时长 60~120ms、峰值 0.6±0.02、首尾采样严格为 0、
首尾 1ms 峰值 ≤ 半峰值（证明淡入淡出真的在）、质心排序 grass<field<path 且 path−grass ≥ 900Hz。

Godot 侧独立复算了一遍（`_mdtest/footstep_check.gd` 的 S2，直接读 `AudioStreamWAV.data` 的 PCM）：
三帧数 1984/1323/2426、时长 90.0/60.0/110.0ms、峰值都是 **0.600**、首尾采样都是 **0.000000** —— 与 Python 完全一致。

### 2.2 与老素材的响度差（**要总策划定**）

老 `step_1`/`step_2` 是 80ms / 峰值 **0.85** / rms 0.206 与 0.1745；新的三条按任务书要求峰值 **0.6**，
rms 0.0735~0.0966 ⇒ **脚步比原来小约 6~8dB**（约一半响度）。若听着觉得脚步太轻，
最小改法是把 `lab/_mk_steps.py:29` 的 `PEAK_TARGET = 0.6` 改成 `0.85` 重跑 `--write` + `--import`，
下面 S2 的断言同步改 `PEAK_TARGET` 常量即可（其余一行不用动）。

### 2.3 `.import` 用 PCM 不用 QOA（**特意改过**）

Godot 对新增 WAV 的默认是 `compress/mode=2`（QOA，有损）。三个 `.import` 落地后我手动改成
`compress/mode=0`（16bit PCM），理由和 H2 把 28 条语音从 QOA 改 PCM 完全一样：
**QOA 在 60~110ms 的宽带瞬态上最容易留金属味/预回声**，而这三条又全是噪声爆发。
老 `step_1.wav.import` 也只有 `compress/mode=0`，口径一致。

## 3. main.gd 接线

- 触发点仍是原来那一个（`scripts/main.gd:349-356`）：`moving` 为真才累计**真实位移**
  `before.distance_to(tl.char_pos)`，走满 `STEP_STRIDE`（60px，`scripts/main.gd:19`）响一声。
- `_tick_footstep(moved: float, at: Vector2)`（`scripts/main.gd:438-449`）新增第二参 `at`，
  调用方传 `tl.char_pos`（**走完这一步之后**的坐标，即「新落点脚下」）。判类走
  `Aud.footstep_key(cur.shapes, at)`；`tl.current()` 为 null 时兜底 `step_grass`。
- 同一材质内部的「两只脚」：不再需要第二条素材，用 `Aud.play(key, 1.0 / 0.985)` 的 **±1.5% 音高交替**
  （`_step_alt` 翻转）。`Aud.play` 因此加了可选参数 `pitch`（`scripts/audio.gd:143`），
  并且**每次调用都显式写回 `pitch_scale`**——池里 8 个 `AudioStreamPlayer` 是复用的，
  不写回的话上一次的变调会粘到下一发上（这条有专门用例，见 S2 最后两条）。
- 三件「不许破」的行为，逐条核对过：
  1. **走不动不响**：位移 0 ⇒ 累加器不涨；且 `moving` 为假的分支原本就 `_step_accum = 0.0`（`scripts/main.gd:357-358`），没动。
  2. **撞墙不响**：`tl.move_space` 撞墙后 `tl.char_pos` 不变 ⇒ `distance_to` = 0 ⇒ 累加器不涨。
     这条由老门禁 greybox 的 `WALL_STOP_Y=880` 与 sed 不变的 `blocked_at_step` 兜着。
  3. **时间轴跳帧不响**：`_tick_footstep` 只在 `_process_space` 里调，`_process_time` / `_after_time_step` 从不调（没加）。
- 虚化（进屋 / 贴墙）走 A/D 时 `_process_space` 在 `tl.phasing` 分支就 return 了（`scripts/main.gd:334-339`），
  所以虚化中**依旧不响脚步**——这是原有行为，我没改。

## 4. 门禁实跑

### 4.1 S1/S2 自检（`_mdtest/footstep_check.gd`，新增）

```powershell
$g = "D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
cmd /c "`"$g`" --headless --path . -s res://_mdtest/footstep_check.gd > lab\_out_footstep.txt 2>&1"
```

```
AUDIO_READY streams=16 buses=Master,Ambient,SFX ambient= missing=
PASS S1 a1_1926 (2048,1200) 判成 grass  [got=grass  A1 中部空地]
PASS S1 a5_2026 (2048,1664) 判成 grass  [got=grass  A5 环道内岛中心]
PASS S1 a1_1926 (2064,1504) 判成 path   [got=path   A1 主干道（road:true 的 rect）]
PASS S1 a5_2026 (2048,900)  判成 path   [got=path   A5 竖车道（label=路 的 polygon）]
PASS S1 a1_1926 (300,2700)  判成 field  [got=field  A1 南边大片田]
PASS S1 a1_1926 (3712,416)  判成 field  [got=field  A1 东北田块（无 label、solid=false 的 rect）]
PASS S1 a5_2026 (2100,1690) 判成 grass  [got=grass  内岛边上：只测 bbox 会把环道内岛判成路]
PASS S1 a5_2026 (2080,1560) 判成 grass  [got=grass  内岛偏北（离环道只隔 70px）]
PASS S1 a5_2026 (1000,1664) 判成 path   [got=path   A5 西侧主路（road:true 的 rect）]
PASS S1 a5_2026 (2048,1864) 判成 path   [got=path   start_pos 本身落在环道上（开局第一声就是石板）]
PASS S1 样例覆盖草/路/田三种结果  [kinds=grass,path,field]
INFO label 含「田」的 shape 数 = 0（0 = 田仍然只有「无 label 的 rect」这一种写法）
PASS S2 ready_check().streams == 16（F5 之前是 13）  [streams=16]
PASS S2 没有加载失败的 key
PASS S2 step_grass 采样率 == 22050 / 单声道 / 16bit PCM / 时长 90.0ms / 峰值 0.600 / 首尾 0
PASS S2 step_path  采样率 == 22050 / 单声道 / 16bit PCM / 时长 60.0ms / 峰值 0.600 / 首尾 0
PASS S2 step_field 采样率 == 22050 / 单声道 / 16bit PCM / 时长 110.0ms / 峰值 0.600 / 首尾 0
PASS S2 老的 step_1 / step_2 仍留在表里
PASS S2 play(key, 0.985) 把变调写进池播放器  [pitch_scale=0.985]
PASS S2 下一次 play(key) 把变调写回 1.0（不粘上一发）  [pitch_scale=1.000]
FOOTSTEP_CHECK_DONE fails=0
FOOTSTEP_OK 判类(草/路/田 + 环道内岛) / 三个 WAV 22050Hz·16bit·mono·60~120ms·峰值0.6 / streams 13→16
```

> S2 的「改前 / 改后」：`ready_check().streams` **13 → 16**（8 SFX + 5 环境底噪 → +3 档脚步）；
> `SFX_PATHS` 的 key 数 **8 → 11**。

### 4.2 六套回归（全绿）

| 套件 | 结果 |
|---|---|
| `greybox_check` | `WORLD_OK=true` `START_OK=true` `HOTSPOTS_OK=true` `REACH_OK=true` `UNEXPLAINED_BLOCKS=0` `RUN_EXIT=0` |
| `scene_bake_check` | `SCENE_BAKE_CHECK_DONE fails=0 checks=3048` |
| `phasing_check` | `PHASING_CHECK_DONE fails=0 warns=0` |
| `sort_check` | `SORT_CHECK_DONE fails=0` |
| `npc_check` | `NPC_CHECK_DONE fails=0` |
| `hearsay_check` | `HEARSAY_CHECK_DONE fails=0 warns=0`（内含它自己跑的 phasing / scene_bake / greybox 三项复核，全 PASS） |

`scene_bake` 的 **checks 是 3048 而不是任务书写的 3046**：这个数随 `data/frames.json` 的 shape 数量走，
而工作区里 `data/frames.json` 现在本来就有**别的任务留下的未提交改动**（`git status` 里 ` M data/frames.json`）；
`scene_bake_check.gd` 全文不碰音频，我这次改动不可能影响它。fails=0，判定通过。

### 4.3 greybox 基线（逐位不变）

```
FRAME[0] a1_1926 year=1926 solids=238 hotspots=10
FRAME[1] a2_1951 year=1951 solids=299 hotspots=11
FRAME[2] a3_1976 year=1976 solids=379 hotspots=13
FRAME[3] a4_2001 year=2001 solids=649 hotspots=12
FRAME[4] a5_2026 year=2026 solids=834 hotspots=8
REACH_MAP={ "standable": 15101, "to_a5": 13613, "blocked_at_step": [145, 155, 793, 395], "band_total": 288, "band_full": 288, "band_ratio": "100%", "ratio": "90%" }
SPACE_MOVE_DX=40.0 (期望 40)   WALL_STOP_Y=880.0 (期望 864~880)   UNEXPLAINED_BLOCKS=0
```

与任务书给的基线（solids=238/299/379/649/834、standable=15101、to_a5=13613、blocked_at_step=[145,155,793,395]）**一字不差**。

### 4.4 老门禁 `audio_check.gd` 会红一条（**不在白名单，未修**）

```
FAIL G6 ready_check().streams == 13  [streams=16]
AUDIO_CHECK_DONE fails=1
```

它把 `const EXPECT_STREAMS := 13` 写死了（`_mdtest/audio_check.gd:44`），加三档脚步必然变 16。
`audio_check.gd` **不在本任务改动清单**里，所以我没动它。请批一行改法：

```gdscript
const EXPECT_STREAMS := 16   # _mdtest/audio_check.gd:44，13 → 16（F5 三档脚步）
```

`_mdtest/audio_check.gd` 的其余 12 条（G1–G4/G7 与 13 个老 WAV 的时长峰值接缝）全 PASS，
`_mdtest/audio_wire_check.gd` 不受影响（它自带一份 8 key 的旧表 + FakeAud，不读 `SFX_PATHS`）。

## 5. 未做 / 需要裁定的

1. **听感零验证**：headless 音频驱动是 dummy，我只能做数值（时长 / 峰值 / 质心 / 频段占比 / 首尾）。
   「三档听起来确实不一样」必须真机走一遍（A1 土路 → A5 环道 → A1 田里各走几步）。
2. **`audio_check.gd` 的 `EXPECT_STREAMS`**（§4.4），需要一行授权或由我下一轮改。
3. **A5 没有田**：a5 只有一个 `[3600,320,880,384]` 的大田块，且不在主环道上、离出生点很远；
   所以 S1 的两个「田」用例只能都放 A1。这不是没测，是数据里 A5 的可站立田块没有代表性采样点
   （硬要走过去得穿半个地图）。若总策划要求 A5 也有田声，得先在地图上加田块（那是 `data/frames.json` 的事，本任务禁改）。
4. **田的判定依赖隐式约定**：「无 label、非 road、solid=false 的 rect = 田」。哪天有人给田块补上 label
   （比如 `label:"田"`），判类会退回草地（因为 `_is_field_rect` 要求 label 为空）。`footstep_check.gd` 里留了一行
   `INFO label 含「田」的 shape 数 = 0` 当哨兵，数值一变就能看见。
5. **路面细分没做**：土路 / 石板 / 水泥按任务书都归 `step_path`，靠同一个素材。真要分开得在
   frames.json 里给路块加材质标记（禁改）+ 再加素材，属于下一轮。
6. **`路标` 不算路**（4 个 rect 的立牌）；**河 / 坝 / 房子**走不进去，判到也只会是草地。
7. **`start_pos` 落在环道上**（a5 `(2048,1864)` 判成 `path`）——开局第一声就是石板。这是数据位置决定的，
   不是判类错；若希望「开局站在草上」，要动 `start_pos`（禁改）。

## 6. 改动清单

| 文件 | 变更 |
|---|---|
| `scripts/audio.gd` | `+101/-2`：`SFX_PATHS` 加 3 个 key（`:26-31`）；`play()` 加可选 `pitch` 并每次写回 `pitch_scale`（`:140-153`）；新增 F5 段 `STEP_MATERIALS` / `footstep_material` / `footstep_key` / `_is_road_shape` / `_is_field_rect` / `_in_rect` / `_in_polygon`（`:156-235`）；`ready_check` 的注释 13 → 16（`:343`） |
| `scripts/main.gd` | `+16/-7`：调用点传 `tl.char_pos`（`:355-356`）；`_tick_footstep(moved, at)` 按材质取 key + ±1.5% 音高交替（`:438-449`）；两处注释更新（`:68`、`:424-437`） |
| `assets/audio/steps/step_grass.wav` | 新增 4012B / 1984 帧 / 90ms |
| `assets/audio/steps/step_path.wav` | 新增 2690B / 1323 帧 / 60ms |
| `assets/audio/steps/step_field.wav` | 新增 4896B / 2426 帧 / 110ms |
| `assets/audio/steps/*.wav.import` | 新增 3 个，`compress/mode=0`（PCM，非默认 QOA） |
| `lab/_mk_steps.py` | 新增 204 行：确定性合成 + 指标自检（`--write` 才落盘） |
| `_mdtest/footstep_check.gd` | 新增：S1 十点判类 + S2 素材/接线，`fails=0` |
| `docs/FEEDBACK-fixbatch1-F5.md` | 本文件 |

`data/frames.json`、`scripts/world_view.gd`、`scripts/hearsay.gd`、`assets/audio/voice/**` 零改动。