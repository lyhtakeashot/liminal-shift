# FEEDBACK — 装饰草稿 v1（山 / 围栏 / 空房）

执行会话：`d1-dress`（2026-11-27）。任务书：`docs/PROMPT-dress-v1-exec.md` §2 草稿 + §4 D1–D5。
一句话结论：**D1 的「新装饰」口径 MISMATCH=0（逐格、五帧互证），D2/D3/D4 全绿，D5 图已出**；`MISMATCH` 全量口径无法归零，原因是**既有的 8 格路标 + 4 格老井**（不是我新增的），已在 §3 列全，需 lead 裁定。

---

## 1. 加了什么

| 类别 | 数量 | 形状类型 | 新增实心格 | 说明 |
|---|---|---|---|---|
| 山 | 11 座（+11 条非实心山脊亮带） | `polygon` / `solid:true` / `label:"山"` / 色 `#4b5340` | 705 | 7 点锯齿轮廓（脊线剖面 `[0.62,0,0.34,0.06,0.46,0.20,0.55]` 按 seed 轮转、8px 对齐），宽 12~14 格、高 5~8.6 格 |
| 围栏 | 9 段 | `polygon` / `solid:true` / `label:"围栏"` / 色 `#6b5a44` | 100 | 一律 1 格厚（32px），段间留 ≥2 格当门 |
| 空房 | 6 间（6 个新 shell + 6 条 hotspot） | `house` / `solid:true` | 144（墙格） | `empty_s1..s4` 10×5 @ (960/3584/3968/4384,1728)；`empty_n1/n2` 11×7 @ (3104/3552,1248) |
| **合计** | 11 山 / 9 围栏 / 6 空房 | | **949** | 每帧新增形状 37 条（11 山 + 11 亮带 + 9 围栏 + 6 屋） |

每帧形状数：a1 237→**274**、a2 239→**276**、a3 222→**259**、a4 19→**56**、a5 19→**56**（**五帧新增完全同构**，几何逐字节一致；只有 `color`/`note` 允许随年代变，本次连 color 都没变）。

空房 shell：`wings:[[0,0,w,h]]`，`partitions/doors/gate/rooms/furniture/clue` 全空 ⇒ `house_shape.gd` 的 `grid_of()` 出 D=0 / G=0、外墙闭合、四角缺口 28px probe 过不去（与既有 `shen_a5`「封门」同一做法），玩家进不去；`scripts/**` 里没有任何 interior 场景系统，所以无「缺 interior 崩」风险。每间配一条 hotspot（门外一格、`reach:72`、title「空房 · X · 门锁着」、text 讲锈锁/钉窗/空洞回声）。

**围栏为什么是 polygon 而不是 rect**（勘错记录）：`scripts/world_view.gd:248` 对 `rect` 有 `elif label != "": pass`，而 `_is_standing_rect` 只认 `w<=32 且 h<=64` 的小件 ⇒ 1 格厚长围栏（384px）会**背景层不画、前景层也不画 = 看不见的墙**。polygon 分支（:269-287）在 `polygon_tex()` 回 null 时兜底 `draw_colored_polygon`，永远画得出来且不画 label 文字。

## 2. D1 零卡墙（`lab/_dress_verify.py`，三层口径）

| 口径 | 值 | 含义 |
|---|---|---|
| `MISMATCH` | **6510** | 全部实心（含 house）150×112 栅格；**与改动前基线完全相同**（改前也是 6510）⇒ 新装饰零增量 |
| `MISMATCH_NO_HOUSE` | **64** | 只有既有债（见 §3），逐格与改前一致 |
| `MISMATCH_DRESS` | **0** | 本次新装饰五帧逐格一致 ✓ |

每帧 standable（含 house）：a1 14433 / a2 14375 / a3 14295 / a4 14021 / a5 13836。
脚本退出码：`MISMATCH_DRESS==0 → 0`。跑法 `python lab/_dress_verify.py`。

## 3. 既有债（**不是我引入的**，需 lead 裁定）

口径 B 的 64 个有向格全部来自两条既有形状，改前改后逐格相同：

| 来源 | 格 | 方向 | 计数 |
|---|---|---|---|
| 4 根 `路标`（16×32 rect，x=800/1600/2600/3400、y=1732，仅 a4/a5 有） | `(25,54)(50,54)(81,54)(106,54)(25,55)(50,55)(81,55)(106,55)` | a1/a2/a3 → a4、a5（6 个方向） | 6×8 = **48** |
| a1 的 `老井` circle solid r32（a2–a5 同址非实心） | `(63,25)(64,25)(63,26)(64,26)` | a2/a3/a4/a5 → a1（4 个方向） | 4×4 = **16** |

任务书只提了「a1→a4=8」，实测反向还有老井 4 格 × 4 方向 = 16 格，同属既有债。
**D1 全量 MISMATCH 因此无法归零**；我没有去改既有形状（§3 禁止），其余形状按零差额执行（`MISMATCH_DRESS=0`）。**建议门禁口径定为「新增装饰零差额 + 既有债白名单」**，白名单就是上表 64 个有向格。

## 4. D2 连通性（`_mdtest/greybox_check.gd`）

`REACH_OK=true`、`UNEXPLAINED_BLOCKS=0`、`HOTSPOTS_OK=true`、`WALL_STOP_Y=880`、`WALL_BLOCKED=true`、`TIME_FWD_REACHED=[1,2,3,4]`、`TIME_FWD_PHASING=false`、`A1_WELL_FREE=false`。

改前 / 改后对照（旧版用 `git show HEAD:data/frames.json` 还原后跑、跑完 sha256 校验还原）：

| 指标 | 改前 | 改后 | 判读 |
|---|---|---|---|
| `standable` | 15101 | **14020** | 少 1081 |
| `to_a5` | 13613 | **12532** | 少 1081（**两处差值完全相同** ⇒ 新装饰在五帧里同样不可站，零新增跨帧卡墙） |
| `blocked_at_step` | [145,155,793,395] | [145,155,793,395] | 不变 |
| `band` | 288/288 100% | 288/288 100% | 主路带未被切断 |
| 每帧 solids | 238/299/379/649/834 | 712/773/853/1123/1308 | Δ474 = 37 个新形状（山/围栏按扫描线出多条 rect） |

连通域（`lab/_dress_conn.py`，BFS 4 邻接）：新增连通域**恰好 6 个/帧**，面积 45=9×5 两个、24=8×3 四个，与 6 间空房的室内面积逐一对上 ⇒ **没有围出任何计划外的死区**；主连通域 a1 14247 / a5 12928 格（全图 16800）。

## 5. D3 切帧卡墙（新用例 `_mdtest/dress_switch_check.gd`）

5 帧 × 150×112 = 84k 次 `tl.is_walkable()`（引擎真判定，含 `in_world`），20 个有序对逐格比 `A 可站 && B 不可站`。

```
DRESS_SWITCH_HOUSES=25  (lot 展开 1192/1323/1676/3328/4386 格)
DRESS_SWITCH_STANDABLE  a1 14433 / a2 14375 / a3 14295 / a4 14021 / a5 13836
DRESS_SWITCH_FULL_MISMATCH=6510      ← 与 Python 口径 D1 的 MISMATCH=6510 完全一致（双实现互证）
DRESS_SWITCH_DEBT=52                 ← 白名单内的既有债
DRESS_SWITCH_NEW_MISMATCH=0  WORST_PAIR=0  OK=true   fails=0 checks=20
```

用 **NOLOT 口径**（剔除 A 或 B 帧房屋 lot 内的格子）：房屋随年代变形是既有设计（同一格 A 帧是院子、B 帧是墙），不能当卡墙算。DEBT=52 而非 64 是因为路标 8 格里的 `(25,54)(25,55)` 落在 a1–a3 周家 lot（pos (576,1568)、lot 11×6 ⇒ gy49..55）内，被 NOLOT 排掉 ⇒ 路标 6 方向×6 格 = 36 + 老井 4 方向×4 格 = 16。

## 6. D4 六套回归（重烘后复跑，全绿）

| 套件 | 结果 |
|---|---|
| `scene_bake_check` | `fails=0` **checks=3355**（改前 3048 —— 重烘后 checks 变多，记新数） |
| `phasing_check` | `fails=0 warns=0` |
| `sort_check` | `fails=0` |
| `npc_check` | `fails=0` |
| `hearsay_check` | `fails=0 warns=0`（内嵌 npc/sort/asset_draw/phasing/scene_bake 全 PASS + `greybox REACH_OK=true`） |
| `interior_check` | `RESULT: ALL PASS` |

重烘：先 `--import`，再逐帧 `tools/bake_world_scene.gd -- --frame <id>`，五帧全 `BAKE_DONE`。`scenes/world/world_a{1..5}_*.tscn` 445850/454954/481570/420477/465430 → **503954/513043/539649/476916/523576** 字节（约 +58KB/帧）；`tileset_a*.tres` 未变。

## 7. D5 图

- 顶视图：`lab/_shots/dress_a1.png` … `dress_a5.png`（`lab/_dress_shots.py`，本次新增描洋红边，并**补画 house 墙格与 lot 框**——原 `_map_render2.py` 完全不画 house，空房在图上会消失）。
- 实机：`lab/_shots/dress_shot_village.png`（a5，村口 (760,1664)：西山·北 锯齿山体 + empty_s1 空房 + 主路）、`lab/_shots/dress_shot_south.png`（a4，南半 (1600,3100)：田埂·南一/南二 两根竖围栏 + 山脚·南二 横围栏 + 南屏·二 山头 + 竖车道）。

**按数字说观感（没有视觉模型，不评价"好不好看"）**：

- 山是 7 点锯齿轮廓的深绿 `#4b5340` + 顶部浅绿 `#5f6a4d` 亮带，实机看是「深色山体 + 更亮的锯齿山脊」，边缘有 8px 对齐的折线，不是圆弧。
- **a1–a3 的 6 座南屏山压在田瓦上**（田一直铺到 gy110，绕不开）：新增实心格里有 **366 格落在田块内**（山 322 + 围栏 44）。视觉上是「田里冒出一排绿石头」。这是「五帧 footprint 必须一致」的硬约束下的必然取舍，不是疏漏。
- 空房在实机里被 house base 整块褐色屋顶盖住，**看起来就是一栋关着门的普通房子**；"里头空的"完全靠 hotspot 文案传达，画面本身不表达。

## 8. 需 lead 裁定的点

1. **既有债 8+4 格**（§3）：D1 全量 MISMATCH 归不了零。要么承认白名单、要么另开任务改既有形状（路标加 solid 到 a1–a3？老井五帧统一 solid？）——我没动。
2. **山/围栏没有地表贴图**：`scripts/asset_draw.gd:100` 的 `POLYGON_TILE_KIND` 只有 河/路/岛，`polygon_tex()` 对「山」「围栏」回 null，走 `draw_colored_polygon` **纯色降级**（该文件 :272 注释已把这条登记为既有缺口）。要真好看需美术补「山」地表瓦片 + 改 `POLYGON_TILE_KIND`（两处都不在我这次的范围）。
3. **a1–a3 南屏山压田 366 格**（§7）：可接受 / 要腾出田块 / 要把山往南沿挪（会越出 safe_bottom 3552 更多）。
4. **装饰越界**：东岭·中 越东沿 1 格、西山·北 越西沿 2 格、南屏 6 座压到 y3616（`safe_bottom` 是 3552）。按 lead 的放宽（越界允许、相机 clamp 天然不可见）做的，**没有再写裁剪**；如果后续要有 minimap/全景截图，这几处会露出来。
5. **空房的"空"不可见**（§7）：要不要给空房一个更破的外壳（`ruin`/`grass` 字段？`lu_a3` 有这个先例），或干脆减到 4 间只放南半沿主路。
6. 顺带记录：`_draw_prop` 的 `_draw_label` 无 debug 开关，既有的 4 根 `路标` 会把「路标」二字直接画在地图上（既有现象，非本次引入）。

---

## 9. 复现 / 校验命令

```powershell
$G='D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe'
python lab\_dress_v1.py --check        # 计划 + 压田/违禁盘点（无参只打印，--write 才落盘）
python lab\_dress_v1.py --selftest     # 空装饰跑一遍写盘器，断言两文件字节不变
python lab\_dress_verify.py            # D1 三层 MISMATCH
cmd /c "`"$G`" --headless --path . -s res://_mdtest/dress_switch_check.gd > lab\_out_switch.txt 2>&1"   # D3
python lab\_dress_conn.py              # 连通域前后对照
python lab\_dress_shots.py             # D5 顶视图
```

`data/frames.json` 是**文本级外科插入**（该文件是混合格式，任何 `json.dumps` 都无法字节复现）；`git diff --numstat` 显示 3477 deletions 是行对齐假象，用「旧文逐行子序列比对」验证过 12228/12228 行全保留，纯增行。`--selftest` 断言两文件 byte_identical=True。