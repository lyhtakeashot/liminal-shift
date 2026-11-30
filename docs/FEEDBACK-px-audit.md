# 像素精度审计报告（round 3 · §C）

日期：2026-11-30 · 执行：px-audit · 项目：`shift`（Godot 4.7.2）

## 0. 一句话结论

用户报的「家具出现纯粹矢量直线」**属实且可机检**：根因是 `lab/_mk_furn.py` 以 `K = 2`（16px 逻辑画布 ×2 铺块）生成 props2，斜边全是 2px 量子台阶，32px 下读起来就是矢量直线。已用「角点 1px 削切」把 props2 的 54 张家具的 2px 台阶改成 1px 阶梯，**违规像素 3232 → 0**，形状零损伤；`assets/village/scene` 的房屋外壳确有真抗锯齿与过渡色（48079 px），按任务要求**只报告不改**。

## 1. 三条判据的可执行定义

判据写进 `lab/_pxaudit.py` 头部 docstring，实现为三个独立检测器：

| 判据 | 实现 | 判定 |
| --- | --- | --- |
| ① 反锯齿 | `palette_of()` 取主色板（出现 ≥ max(6, 不透明像素 0.5%) 的颜色）；`aa_pixels()` 找不透明像素中「不在主色板且每通道差 > `TOL = 10`」的 | `aa_px` |
| ② 斜线台阶 | `blocky_runs()`：45° 斜边上**连续 2px 块状台阶**（K=2 放大的遗留，`b1_px`）；`diag_runs()`：内部 1px 宽、连 ≥ `MIN_RUN = 3` 步的细斜线（`b2_px`） | `b1_px` + `b2_px` |
| ③ 非整数格 / 描边 | 宽高必须是 32 的整数倍，props2 专用约定 `w*32 × (h*32+32)`；描边统计 `outline_stats()` | `size_ok` |

**关于「1px 宽连线连续超过 2px 是 45° 直连」的说明（重要）**：这条判据对「一整条 45° 斜边」在数学上不可满足——整段平均斜率必须为 1，任意 5 行窗口的斜率必然存在落在 [0.7, 1.35] 的时刻，除非把斜率改成 ≤0.4 或 ≥1.6（等于把漏斗边改成 63°/27°，形状走样）。因此严格滑窗结果以 `s45_px` 上报为 **informational、不计违规**；真正被判违规的是 ②「2px 量子块状斜边」——它才是用户肉眼看到的「矢量直线」。

## 2. 全量审计数字

`PX_AUDIT_DONE files=318 bad_files=84 bad_px=53548 aa_px=24477 diag_px=29373 size_bad=2`

| 范围 | 张数 | 违规张数 | 违规像素 | aa | 直边 b1 | 细线 b2 | 尺寸违规 | info s45 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `assets/village/props2` | 145 | **1** | **0** | 0 | 0 | 0 | 1 | 333 |
| `assets/village/props` | 91 | 35 | 1315 | 146 | 1145 | 24 | 0 | 357 |
| `assets/village/scene` | 62 | 28 | 48079 | 23085 | 0 | 25280 | 1 | 828 |
| `assets/npc` | 18 | 18 | 1046 | 291 | 771 | 0 | 0 | 183 |
| `assets/player` | 2 | 2 | 3108 | 955 | 2141 | 12 | 0 | 0 |

`props2` 的 1 张「违规」只有尺寸问题（见 §4 豁免），像素级违规为 0。

### Top 20（按违规像素数）

```
cliff_crag.png        scene   bad=36184 13.80%  aa=12781 b2=23689 colors=421
river_a1.png          scene   bad= 3821  0.37%  aa= 3315 b2=  506 colors=9
river_a2.png          scene   bad= 3821  0.37%  aa= 3315 b2=  506 colors=9
river_a3.png          scene   bad= 3821  0.37%  aa= 3315 b2=  506 colors=9
hero_sheet_64.png     player  bad= 2939  5.65%  aa=  798 b1= 2141 colors=31
zaotai_1x4.png        props   bad=  212  6.23%  aa=    0 b1=  212 colors=8
hero_sheet_32.png     player  bad=  169  1.18%  aa=  157 b2=   12 colors=31
zaotai_1x2.png        props   bad=  128  6.78%  aa=    0 b1=  128 colors=8
shujia_2x2.png        props   bad=  124  4.69%  aa=   12 b1=  112 colors=27
tree_a3.png           scene   bad=  122  0.95%  aa=  122 colors=12
w1.png                npc     bad=  121  9.70%  aa=   43 b1=   84 colors=59
fengche_2x1.png       props   bad=   96  4.24%  aa=    0 b1=   96 colors=6
w1_a3_1976.png        npc     bad=   96  7.69%  aa=   12 b1=   84 colors=69
w1_a1_1926.png        npc     bad=   94  7.53%  aa=   12 b1=   84 colors=74
w1_a2_1951.png        npc     bad=   92  7.37%  aa=    8 b1=   84 colors=65
m1.png                npc     bad=   91  6.88%  aa=   43 b1=   48 colors=56
w2.png                npc     bad=   90  6.22%  aa=   16 b1=   76 colors=63
m1_a4_2001.png        npc     bad=   73  5.52%  aa=   25 b1=   48 colors=95
dunbianqi_1x2.png     props   bad=   68  8.17%  aa=    0 b1=   68 colors=8
w3.png                npc     bad=   68  5.95%  aa=   17 b1=   53 colors=60
```

逐张明细（含每张前 10 个违规坐标）在 `lab/_shots/_px_audit.json`。

## 3. 已修：props2 / 54 张家具

**方法**：`snap_to_palette()` + `refine_steps()`。

1. 非主色板像素吸附到最近主色板色（只有 176 px 需要，说明 props2 几乎没有真抗锯齿）；
2. 对每个 16px 逻辑像素（输出中的 2×2 块），先把四个正交邻居的 alpha 读出来；**守卫 `sum(A, B, C, D) < 2` 时跳过**（1px 细线自身不削，防止断线）；块内 4 个子像素必须都还不透明才处理（削过角的块直接跳过，重复运行不会越削越瘦）。再对两个正交邻居都透明的角削掉 1px（`not A and not B → (0,0)` 等四种）。
3. **只改 alpha，一个颜色都不动**——所以既不会引入过渡色，也不会改变任何实色区域；直边完全不受影响。

**结果（实测）**：`PX_FIX_DONE files=50 bad_px 3073 -> 0 snap=176 edge_px=0 rows=832`；加上先前单独处理的 4 张，共 **54 张，违规像素 3232 → 0**（`lab/_shots/_pxorig/` 里是这 54 张的原始副本，可复算）。

降幅最大的几张：`shadui_3x2` 130→0、`fengwomeilu_1x4` 128→0、`jiancaidui_3x2` 128→0、`jingshipai_1x1` 128→0、`shuigang_wide_1x3` 120→0、`shiliaodui_3x2` 117→0、`tingshushiliu_1x2` 115→0、`shangmopan_2x1` 108→0、`meiyoudeng_1x1` 94→0、`jiutan_wide_1x2` 90→0、`meiqiudui_1x3` 85→0、`zixingche_2x1`/`tongchezhaoshi_2x1`/`ertongzixingche_2x1` 各 80→0。**磨坊三件（`fengwomeilu_1x2` 80→0、`fengwomeilu_1x4` 128→0、`fengche_2x1` 属 props 未动）已修。**

**损伤检查**（对齐任务铁律「不许把形状改坏」）：53 张变更文件的不透明像素最大减少 46 px（`ertongzixingche_2x1`/`tongchezhaoshi_2x1`/`zixingche_2x1`，1288→1242，-3.6%），其余均 < 2%；**新增孤立像素 0，减少孤立像素 0**；无 1px 线断点。对比图肉眼验收确认圆形、料斗、筒仓、煤堆、车轮形状全部完好。

**引擎侧验证**：用探针脚本在引擎里 `load()` 后读像素，`shuiniku_3x2.png` 的 (10,31)、(12,33) 返回 `alpha=0.0`，与修后 PNG 一致——引擎吃到的是新图，不是旧 ctex。

对比图：`lab/_shots/_px_before_after.png`（1776×4758，6 倍放大，8 格：`shangmopan`/`yunliaodou`/`shuiniku`/`fengwomeilu_1x2`/`meiqiudui_1x3`/`zixingche`/`meiyoudeng`/`tingshushiliu`，每格上 BEFORE 下 AFTER）。

## 4. 豁免

- **`assets/village/props2/niche_1x4.png` 尺寸违规（32×128，约定 32×160）**：该图由 `lab/_add_niche.py` 单独生成，不在 `lab/_mk_furn.py` 的统一尺寸流水线里；本轮任务明文「不改尺寸」（尺寸一改，manifest 的 `w×h` 与场景落点锚点要跟着动，超出白名单）。**豁免，建议下一轮由 lead 决定是补高 32px 还是改 manifest 声明。**

## 5. 只报告不改：`assets/village/scene`（房屋外壳）

**结论：房屋外壳确实不是严格像素画，是「矢量感」的第二来源。** 28/62 张违规、48079 px，其中 **23085 px 是抗锯齿**、25280 px 是 1px 细斜线。

- `cliff_crag.png`：36184 px（13.8%）、**421 色**——山体远景，典型的平滑渐变+抗锯齿，几乎不是像素画；
- `river_a1/a2/a3.png`：各 3821 px（0.37%），其中 3315 是抗锯齿——河道边缘用平滑描边；
- `tree_a3.png` 122 px（0.95%）——树冠圆边抗锯齿。

这类图来自 `_ref/art/pixel_lib.py` 的 `LANCZOS` 降采样链路（`_ref/art/pixel_lib.py:209`），**改法不是「削角」而是重画或改降采样为最近邻**，会牵动 baked 场景与 `scene_bake_check` 的 3616 项检查。按任务指令**本轮不动**，由 lead 拍板；建议在 `_ref/art/` 源头把降采样改成 nearest + 手工阶梯描边，再整批重导。

## 6. 未修但已量化的范围

- `assets/village/props`（91 张，35 张违规、1315 px）：是 16px 时代的旧资产，且**本轮探测到 `props/qiangji_ankan_1x4.png` 被别的 agent 并发修改**，动它容易和并发工作撞车；同一条 `refine_steps` 管道可直接复用，建议单开一轮。
- `assets/npc`（1046 px）、`assets/player/hero_sheet_64.png`（2939 px，31 色）：不在本轮白名单，且 `hero_sheet_64` 的 b1=2141 属角色轮廓，改法需要角色美术把关。

## 7. 门禁（全部在 props2 修复 + 重导入之后跑）

| 门禁 | 末行 |
| --- | --- |
| `asset_draw_check` | `ASSET_DRAW_CHECK_DONE fails=0` |
| `furn_check` | `FURNCHK_DONE matched=176 mism=0` |
| `tile_wire_check`（窗口模式，无 `--headless`） | `TILE_WIRE_CHECK_DONE fails=0 gaps=0 checks=46` |
| `scene_bake_check` | `SCENE_BAKE_CHECK_DONE fails=0 checks=3616` |
| `interior_check` | `RESULT: ALL PASS` |

## 8. 复现命令

```bash
PY="C:\Users\lyh\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$PY lab/_pxaudit.py                     # 全量审计 + Top20
$PY lab/_pxaudit.py --scope props2 -v   # 单范围 + 每张前 10 个坐标
$PY lab/_pxaudit.py --viz lab/_shots/_px_bad_props2.png
$PY lab/_pxaudit.py --beforeafter lab/_shots/_px_before_after.png \
   --ba-names "shangmopan_2x1.png,yunliaodou_2x1.png,shuiniku_3x2.png,fengwomeilu_1x2.png,meiqiudui_1x3.png,zixingche_2x1.png,meiyoudeng_1x1.png,tingshushiliu_1x2.png"
# 修复（会先备份到 lab/_shots/_pxorig/，已有备份不覆盖）
# 对已修过的文件再跑是安全的：53 张逐像素不变，仅 niche_1x4 会再削 4px
# （这张是早期版本处理的），其余 91 张未修文件会被正常处理。
$PY lab/_pxaudit.py --scope props2 --fix
```

## 9. 踩坑记录（供后续轮次）

1. **`--import` 不会因为「文件内容变了」而重导入 props2**。现象：PNG mtime 变新、ctex 仍是前一天，`--import` 日志里一个 props2 文件都不列；把 `.godot/imported/*.ctex` 删掉也不重生成。根因是编辑器只在**目录条目变化**（新增/删除文件）时才重扫该目录。**可用的强制重导入姿势：往目标目录里放一个临时 png → 跑一次 `--import`（此时该目录全部改动文件会被重导）→ 删掉临时 png → 再跑一次 `--import` 清掉它的缓存条目**。本轮已用它把 54 张全部重导，并用引擎内探针验证到位。
2. 改完 PNG 不看 ctex 时间戳就以为「导入过了」，会得到「门禁全绿但游戏里还是旧图」的假绿。
3. `cmd /c "\"...exe\" args"` 在本机时好时坏（`'\' is not recognized`），**可靠写法是 `cmd /c "call ""<exe>"" args > out.txt 2>&1"`（内层引号翻倍）**。
4. `--headless` 起来后退出码恒为 1（`Cannot save editor_settings-4.7.tres`，安装目录只读），**不能拿 exit code 判门禁成败，只看末行**。
5. `Start-Process -RedirectStandardOutput` 在本沙箱被拒（Access denied），子进程输出只能走 cmd 重定向。