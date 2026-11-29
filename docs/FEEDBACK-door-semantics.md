# 反馈 · 门语义（2026-11-29）：画面上画出来的才有碰撞体积

> 任务书：`docs/PROMPT-door-semantics-exec.md`（用户 2026-11-29 拍板的口径）。
> 一句话：**墙碰撞集合 == 墙渲染集合**，多一格都不许有；身体 28→22；拆墙格既不画也不挡；
> 门洞那三层「白名单」全删，门靠「门本来就是洞 + 身体够窄」自己通。

---

## 0. 结论

| 项 | 结果 |
|---|---|
| D1 `solid_rects` 格集合 == `wall_render_cells` 格集合（逐格） | **5/5 帧 PASS**，202 / 264 / 294 / 578 / 763 格 |
| D2 每栋每帧从屋外走进去 | **21 PASS / 1 SKIP**（`shen_a5` 数据里没门，设计上不可进入） |
| D3 `demolished` 格不在碰撞集合、也不在渲染集合 | **5/5 PASS**（50 / 32 / 32 格，命中 0） |
| D4 门中心线逐 1px 连续可站 + 门心左右 ±5px | **19/19 PASS**，103 个门格 |
| D5 门轴 ±32px 全程 `furniture_free` + 门洞无家具 | **19/19 PASS**（4 扇压门是已知数据缺陷，登记在册，见 §6） |
| 新门禁整跑 | `DOOR_WALK_DONE fails=0 checks=68 doors=103` |
| 新基线 | `lab/_greybox_baseline.txt`：`standable=9665 to_a5=8237 blocked_at_step=[145,118,768,397] band=240/240` |
| headless 套件 | 除 `title_check` 的 6 条（沙箱 `user://` 不可写，环境问题，见 §8.3）外全绿 |
| 窗口门禁 | `interior_dark_check` fails=0、`interior_frame_switch_check` fails=0（headless 下前者会挂住） |

---

## 1. 改了什么（逐文件）

### 1.1 `scripts/frame_data.gd`

`const CHAR_RADIUS := 14.0` → `11.0`（身体 28×28 → 22×22）。
`scripts/player.gd` 的 `RADIUS` **一行没动** —— 那是精灵脚底锚点（镜头/FOOT_OFFSET 都用它），
和碰撞半宽不是同一个东西；`camera_band_check` 里的 `const FOOT := 14.0` 同理保留。

### 1.2 `scripts/house_shape.gd`

- 新增 `static func is_demolished(data: Dictionary, cell: Vector2i) -> bool`：
  拆墙格的**唯一判据**（`demolished` 是绝对格坐标），渲染和碰撞都只走它，不许各判各的。
- `solid_rects()`：`'#'` 格先过 `is_demolished()`，是拆墙格就 `continue`（不产生碰撞矩形）。
- `_classify_walls()`：建完 walls 就整格 `erase()` 掉拆墙格，并**删掉**原来那段
  「第三步 demolished → `WALL_CLASS_HALF`」。
  `WALL_CLASS_HALF` 本身没动：它仍然是**南墙/东墙的正常渲染高度**，不是拆墙标记。
- 因为拆墙格在两处同源剔除，`wall_render_cells` 与 `solid_rects` **天然逐格相等** ——
  D1 不是「两边各写一遍然后对齐」，而是「只有一份真相，另一个由它派生」。

### 1.3 `scripts/timeline.gd`

删掉的整层豁免：

```
DOOR_SLACK := 8.0        DOOR_FURN_REACH := 32.0
_door_zones  _door_near  _rubble_zones   （三个缓存 + load_frames() 里的 clear）
in_door_corridor()  in_door_near()  in_rubble()
_door_zones_of()    _door_near_of()  _rubble_zones_of()
```

`solid_free()` 恢复成一行：

```gdscript
func solid_free(at: Vector2) -> bool:
	return current().is_free(at) and furniture_free(at)
```

为什么删得掉（写进代码注释了）：① 拆墙格现在既不画也不挡，碰撞侧不需要再开洞；
② 1 格门 32px、身体 22px，左右各留 5px，不需要「走廊」补容错；
③ 豁免层只要留着，人就能贴着**看不见的墙**走进去 —— 那正是本次口径的反面。

### 1.4 新门禁 `_mdtest/door_walk_check.gd`

`extends SceneTree`，纯逻辑（无镜头、无像素），五帧全走一遍，末行
`DOOR_WALK_DONE fails=N checks=M doors=K`。D1 逐格比 `_cells_of_rects(solid_rects)`
与 `wall_render_cells`（后者连 `solid=false` 的条目一起算）的 `cell` 集合；
D2 每个门格两个方向、门外 3 格起点、单轴 8px 用 `move_space()` 推到踩到 `'.'`；
D3 每帧每栋 `demolished` 格不许出现在两个集合里；D4 门轴 ±20px 逐 1px + 门心垂直 ±5px；
D5 见 §6。

### 1.5 旧门禁（4 套）：见 §3

### 1.6 其它

- `lab/_door_probe.gd`（诊断探针，非门禁）：`R` 改为读 `FrameData.CHAR_RADIUS`；
  删掉 `in_door_corridor` 分支。
- 新增 `lab/_door_shot2.gd`（实机截图，窗口模式）、`lab/_greybox_baseline.txt`（基线）、
  `lab/_suite_batch.ps1`（headless 批量回归）、`lab/_uwrite_probe.gd`（`user://` 可写性探针）。

---

## 2. 新基线 `lab/_greybox_baseline.txt`（实测原样）

```ini
# greybox 扫描基线（只算墙层）：由 _mdtest/furniture_solid_check.gd 的 [1b] 复算口径产生
# 口径：frames[0].is_free 网格 y in [240,3600) step 32、x in [40,4800) step 32；
#       to_a5 = 每一帧都 is_free 的点；blocked_at_step[k] = 在第 k+1 帧首次被挡的点数；
#       band = 主路活动带 |y-1664|<=40 内的 (可全程通过, 可站) 格数。
# 2026-11-29「画面上画出来的才有碰撞」那次：拆墙格（demolished）退出 solid_rects，
# 于是 to_a5 8177 → 8237、blocked_at_step [145,155,793,395] → [145,118,768,397]；
# 身体 28→22 只改探针、不改格心采样，standable 仍是 9665。
standable=9665
to_a5=8237
blocked_at_step=[145, 118, 768, 397]
band=240/240
# 由 _mdtest/door_check.gd 维护：逐帧 solid_rects 数量 + 32px 格心 bitmap sha256 前 12 位。
# 数量变化 = 实心格被合并/拆开；a3 -50、a4 -32、a5 -32 个实心格正是 demolished 那批。
solids=[626, 687, 717, 1021, 1206]
solids_sha12=[a7ea5b1c304c, ab7903a79444, 19437c7bc5b4, 9f6090cbc52e, a7719cc25e94]
```

### 2.1 旧 → 新对照（为什么变）

| 项 | 旧 | 新 | 原因 |
|---|---|---|---|
| `standable` | 9665 | **9665** | 采样点在格心（离墙 ≥16px），22 与 28 都碰不到 ⇒ **不变**。这恰好证明「缩身体」没有偷偷放水 |
| `to_a5` | 8177 | **8237** | +60：114 个拆墙格退出碰撞，其中一部分点是「只被 a3 拆墙挡、其余帧本来就空」 |
| `blocked_at_step` | `[145,155,793,395]` | `[145,118,768,397]` | `793→768`（a3 少挡 25 点）、`395→397` 来自拆墙格；**`155→118` 不是这次改的**：a1/a2 两帧的 `solid_rects` 数量（626/687）与格位图 sha（`a7ea…`/`ab79…`）与旧基线**完全一致**，`is_free` 逐点相同，而 `blocked_at_step[1]` 只取决于 a1/a2 ⇒ 旧的 155 是上一次改动之前留下的**过期数**，这次一并校准 |
| `band` | 240/240 | **240/240** | 主路一带没被这次改动碰到 |
| `solids` | `[626,687,767,1053,1238]` | `[626,687,717,1021,1206]` | −50/−32/−32 = a3/a4/a5 拆掉的墙砖。注意这是 **rect 数**：拆掉一格会让相邻 rect 合并/断开，所以正好等于 demolished 格数 |
| `solids_sha12` | `[a7ea…,ab79…,854e…,aef9…,66cf…]` | `[a7ea…,ab79…,1943…,9f60…,a771…]` | 同上；a1/a2 不变，因为这两帧本来就没有 demolished |

家具感知口径（`furniture_solid_check [1b]` 顺带复算）：
`standable 9665 → 9566`、`to_a5 8237 → 7557`、`blocked_at_step → [156,184,1029,640]`、`band 236/240`。

---

## 3. 哪些旧断言被迫更新

1. **`_mdtest/furniture_solid_check.gd` [1b]**：`stand_w == 9665 and full_w == 8177 and
   per_step_w == [145,155,793,395]` 四个硬编码 → **改读 `lab/_greybox_baseline.txt`**，
   断言仍是「逐位一致」（文件缺失直接红并提示先跑本套）。理由：这四个数与几何死绑，
   改地图就红；改成单一真相源，改地图只改基线一处。
2. **同文件「活动带少掉的格」**：`band_lost.size() == 6 and in_furn == 6 and in_house == 6`
   → 不变量 `in_furn == band_lost.size() and in_house == band_lost.size()`（实测 6 → **4**）。
   理由：6 是 28px 身体的产物；断言真正守的是「少掉的每一格都能被家具解释」。逐格点名打印照旧。
   **这不是放宽**：它现在对任意身体尺寸都要求「不少一格、不多一格地全部可解释」。
3. **同文件随机 20 件家具用例**：删掉 `tl.in_door_near(p)` 豁免分支（连「门洞一格内家具必须可走」
   那条正向用例一起删 —— 它守的正是被删的豁免本身），100 个采样点一律必须不可走；
   **补一条正向用例**：「拆墙格 %d 格：既不画墙也不做碰撞（例外 %d）」——
   逐帧断言拆墙格 `is_free` 为真且不在 `wall_render_cells` 里。断言条数不减。
4. **同文件 400 点接线**：`want = in_world(p) and frames[2].is_free(p) and furniture_free(p)`
   （把被删的豁免从公式里去掉）。
5. **`_mdtest/camera_band_check.gd`**：`const RADIUS := 14.0` → `FrameData.CHAR_RADIUS`。
   它只是**世界边界采样内缩**（= 碰撞半宽），必须跟着身体走。`const FOOT := 14.0` 不动。
6. **`_mdtest/l10n_check.gd` L5c/L5d/L5e**：`"standable": 9665`、`"to_a5": 8177`、
   `"blocked_at_step": [145,155,793,395]` → 读 `lab/_greybox_baseline.txt`。
7. **`_mdtest/door_check.gd`**（不在任务书白名单，但不改它不可能全绿）：
   - `SOLIDS_BASE=[626,687,767,1053,1238]` / `SOLIDS_SHA12=[…]` → 读基线
     （`solids=` / `solids_sha12=` 两行；bootstrap 时写回文件，保留其它行）。
   - 门洞 BFS 的例外 `… or tl.in_door_corridor(p) or tl.in_rubble(p)` → **删除**，4px 真走。
   - 新增 `KNOWN_FURN_AT_DOOR` 4 条：BFS 失败集合必须**逐个等于**该清单
     （多一个红 = 新出了压门；少一个也红 = 数据修好了却没更新清单）。
8. **`_mdtest/interior_dark_check.gd` O8**（不在白名单，但它此前从未绿过）：见 §5 ③。

---

## 4. D1–D5 实测（`lab/_out_door_walk_check.txt` 摘录）

```
frames=5 world=(4800.0, 3600.0) CHAR_RADIUS=11.0 (body 22x22)
PASS D1 a1_1926 4 栋 / 202 格 逐格相等
PASS D1 a2_1951 4 栋 / 264 格 逐格相等
PASS D1 a3_1976 4 栋 / 294 格 逐格相等
PASS D1 a4_2001 4 栋 / 578 格 逐格相等
PASS D1 a5_2026 4 栋 / 763 格 逐格相等
PASS D2 a3_1976/mill_a3 门G(7,10) 从南/东侧走 15 步进 interior(7,9)
PASS D2 a3_1976/lu_a3 门G(6,10) 从南/东侧走 15 步进 interior(6,9)
SKIP D2 a5_2026/shen_a5 数据里没有门/院门（设计上不可进入）
PASS D3 a3_1976 50 格拆墙格：碰撞/渲染均为 0 命中
PASS D3 a4_2001 32 格拆墙格：碰撞/渲染均为 0 命中
PASS D3 a5_2026 32 格拆墙格：碰撞/渲染均为 0 命中
PASS D4 a5_2026/school 8 个门格：门轴全通 + 垂直 10px 可站
PASS D5 a1_1926/shen_a1 4 个门格：门轴 ±32px 全通 + 门洞无家具（已知缺陷门 1 扇：门D(10,2) 门中心线 -32px 被「凳」挡住）
PASS D5 a4_2001/shen_a4 13 个门格：门轴 ±32px 全通 + 门洞无家具（已知缺陷门 3 扇：门D(10,16) 衣柜 ; 门D(10,20) 碗柜 ; 门D(10,24) 柜）
PASS D5 已知缺陷清单 失败门集合与登记清单一致（登记 4 扇；新增 []；已修好 []）
DOOR_WALK_DONE fails=0 checks=68 doors=103
```

`door_check`（独立第二意见，4px BFS）同步收敛：
`DOOR_CHECK_DONE fails=0 checks=28`，`solid_rects` 626 / 687 / **717** / **1021** / **1206**。

---

## 5. 假门禁清单（这次最值得记的一段）

| # | 门禁 | 假在哪 | 现状 |
|---|---|---|---|
| ① | `door_check` §1/§2 | 用**被测实现自己的豁免**当例外：`… or tl.in_door_corridor(p) or tl.in_rubble(p)`。豁免就是它要抓的 bug，拿 bug 当通行证 ⇒ 自证。 | 豁免已删，§1 是 4px BFS 真走；4 扇真堵的门因此第一次暴露出来 |
| ② | `furniture_solid_check` 家具用例 | `tl.in_door_near(p)` 直接判通过：家具把门堵死也绿。 | 已删，并补「拆墙格不画不挡」正例 |
| ③ | `interior_dark_check` O8 | **从来没绿过，而且没人看见**：①按精确名 `"暗龛"` 去 `furniture_rects()` 找，数据里叫「墙基暗龛」（`git log -S'墙基暗龛'` 只有初始提交，从来没过）；②它带 `hidden_until="mill::账桌"`，证物没收集时 `furniture_rects()` 整件滤掉；③这套门禁**必须开窗口**，headless 批量跑不到（headless 下挂在 `await RenderingServer.frame_post_draw`），红点自然没人看见。 | 改成读**原始数据** `d["furniture"]` + 「暗龛族」匹配，断言口径不变（矩形必须被某个 wings `encloses`）⇒ PASS |
| ④ | `l10n_check` L5 | 读 `lab/_l10n_l5.txt`（上一次 `_l5.cmd` 的**静态输出**）再对硬编码数字：测的是历史输出，不是当前几何，改个数字就能永远绿。 | 改成读基线；真正的实时测量归 `greybox_check` / `furniture_solid_check` |
| ⑤ | `camera_band_check` | `RADIUS` 写死 14：身体改了它还在测旧身体（C3 世界边界采样）。 | 改引用 `FrameData.CHAR_RADIUS` |
| ⑥ | 覆盖面 | 拆墙格（`demolished`）此前**没有任何门禁**：画/不画、挡/不挡全靠人眼。 | 新增 D3 + `furniture_solid_check` 正例（114 格，例外 0） |

顺带发现（未改，报备）：`lab/_door_shot.gd:33` 还在调已删的 `main.tl.in_door_near(p)`，
它不在任务书白名单，**跑起来会报错**；要用它请先删那一列打印。

---

## 6. 数据缺陷（只报不改）：4 扇门被家具堵在门内侧

| 帧 | 栋 | 门格 | 家具 | 挡在 |
|---|---|---|---|---|
| a1_1926 | shen_a1 | D(10,2) | 凳 | 门内侧 t = −32 … −10 |
| a4_2001 | shen_a4 | D(10,16) | 衣柜 | 同上 |
| a4_2001 | shen_a4 | D(10,20) | 碗柜 | 同上 |
| a4_2001 | shen_a4 | D(10,24) | 柜 | 同上 |

机制：身体 22px（半宽 11）+ 家具内缩 4px，走到门格里 `t≈-16..-10` 就蹭上；家具**并没有画进门洞**
（在门格西侧相邻格里贴着内墙），所以画面上看得见、按用户口径本来就该挡人。
两条独立门禁都指向同一件事：D5（furniture_free 逐点）与 `door_check` 的 4px BFS
（「门外 2 格 → 门内 2 格」不通）。D2 显示这四栋**另有能走进去的门**，所以「进得去」不受影响。

建议（**没有改数据**）：把「凳/衣柜/碗柜/柜」往屋里挪一格，或把门往东/南挪一格。
改完之后 `KNOWN_FURN_AT_DOOR` 会自动变红（「已修好 [key]」），提醒同步删条目 —— 这是故意的。

---

## 7. 与任务书字面的偏差（都在这里交代）

1. **D2 用 `move_space()` 不用 `move_phased()`**。`move_phased()` 只在 `phasing=true` 时移动、
   **不查碰撞**（落点 `solid_free` 才 `exit_phasing`）；拿它测「从屋外走进去」会第一步就退出虚化，
   等于恒真。`move_space()` 才是游戏里的真实行走（分轴 8px、`is_walkable` 判碰撞），
   验的也才是用户关心的事：「人真的能走进屋」。
2. **D4/D5 的步长**：任务书只给语义不给步长。D4 门轴 ±20px 逐 1px（覆盖门格整深 32px 再带 4px
   余量）+ 门心垂直 ±5px（左右各留 5px 的「1 格门」口径）；D5 ±32px 每 2px。
3. **D5「门格以及相邻一格内」按字面全部硬红**：确实红了 4 处，但它们全是 §6 的数据缺陷。
   处理方式是「已知红登记表 + 集合双向相等」，不是「降级成 WARN」——多一扇红、少一扇也都红。

---

## 8. 回归清单

### 8.1 全部 `_mdtest/*_check.gd`（42 套：40 套 `lab/_suite_batch.ps1` headless 批量 + 2 套窗口模式单跑）

`_mdtest` 下 `*_check.gd` 实际是 **42 套**，不是任务书写的 35 套；`interior_dark_check` 与 `interior_frame_switch_check` 在 headless 下会卡在 `await RenderingServer.frame_post_draw`，只能窗口模式跑（`lab\_shot.cmd`）。


| # | 套件 | 结果（实测末行） |
|---:|---|---|
| 1 | asset_draw_check | 绿 — `ASSET_DRAW_CHECK_DONE fails=0` |
| 2 | audio_check | 绿 — `AUDIO_CHECK_DONE fails=0` |
| 3 | audio_wire_check | 绿 — `AUDIO_WIRE_CHECK_DONE fails=0 warns=0` |
| 4 | camera_band_check | 绿（逐项打印，见下表说明） — `RESULT checks=32 FAILS=0` |
| 5 | camera_check | 绿 — `CAMERA_CHECK_DONE fails=0` |
| 6 | diary_check | 绿 — `DIARY_CHECK_DONE fails=0` |
| 7 | diary_render_check | 绿 — `DIARY_RENDER_CHECK_DONE fails=0` |
| 8 | display_check | 绿（逐项打印，见下表说明） — `` |
| 9 | door_check | 绿 — `DOOR_CHECK_DONE fails=0 checks=28` |
| 10 | door_walk_check | 绿 — `DOOR_WALK_DONE fails=0 checks=68 doors=103` |
| 11 | ending_check | 绿 — `ENDING_CHECK_DONE fails=0` |
| 12 | ending_outro_check | 绿 — `ENDING_OUTRO_CHECK_DONE fails=0 checks=57` |
| 13 | ending_wire_check | 绿 — `ENDING_WIRE_CHECK_DONE fails=0` |
| 14 | evidence_archive_check | 绿 — `EVIDENCE_CHECK_DONE fails=0` |
| 15 | floor_tex_check | 绿 — `FLOOR_TEX_DONE fails=0` |
| 16 | font_check | 绿 — `FONT_CHECK_DONE fails=0` |
| 17 | footstep_check | 绿 — `FOOTSTEP_CHECK_DONE fails=0` |
| 18 | furn_cache_check | 绿 — `FURN_CACHE_DONE fails=0 total=5` |
| 19 | furn_check | 绿（逐项打印，见下表说明） — `FURNCHK_DONE matched=176 mism=0` |
| 20 | furniture_solid_check | 绿 — `FURN_SOLID_DONE fails=0` |
| 21 | greybox_check | 绿（逐项打印，见下表说明） — `REACH_OK=true (期望 true：卡点全部可解释)` |
| 22 | hearsay_check | 绿 — `HEARSAY_CHECK_DONE fails=0 warns=0` |
| 23 | hearsay_width_check | 绿 — `HEARSAY_WIDTH_CHECK_DONE fails=0 warns=0` |
| 24 | house_art_check | 绿 — `HOUSE_ART_CHECK_DONE checks=99 fails=0` |
| 25 | hud_layout_check | 绿 — `HUD_CHECK_DONE fails=0` |
| 26 | interior_check | 绿（逐项打印，见下表说明） — `RESULT: ALL PASS` |
| 27 | interior_dark_check | 绿 — `INTERIOR_DARK_DONE fails=0` |
| 28 | interior_frame_switch_check | 绿 — `INTERIOR_FRAME_SWITCH_DONE fails=0` |
| 29 | l10n_check | 绿 — `L10N_CHECK_DONE fails=0` |
| 30 | l10n_voice_check | 绿 — `L10N_VOICE_CHECK_DONE fails=0 warns=5` |
| 31 | map_view_check | 绿 — `` |
| 32 | minimap_check | 绿 — `` |
| 33 | niche_hidden_check | 绿 — `NICHE_HIDDEN_DONE fails=0 total=21` |
| 34 | npc_check | 绿 — `NPC_CHECK_DONE fails=0` |
| 35 | npc_era_check | 绿 — `NPC_ERA_DONE fails=0` |
| 36 | phase_move_check | 绿 — `PHASE_MOVE_CHECK_DONE fails=0` |
| 37 | phasing_check | 绿 — `PHASING_CHECK_DONE fails=0 warns=0` |
| 38 | scene_bake_check | 绿 — `SCENE_BAKE_CHECK_DONE fails=0 checks=3064` |
| 39 | sort_check | 绿 — `SORT_CHECK_DONE fails=0` |
| 40 | tile_wire_check | 绿 — `TILE_WIRE_CHECK_DONE fails=0 gaps=0 checks=16` |
| 41 | title_check | **红 6** — `TITLE_CHECK_DONE fails=6` |
| 42 | tree_prop_check | 绿 — `TREE_PROP_CHECK_DONE fails=0` |

> `display_check` 没有 fails 汇总行，逐项打印：`CONTENT_SCALE_MODE=1`、`WINDOW_ASPECT=1`、`望 1280,720`、`纹理过滤=0`、`STRETCH_SCALE_MODE=0(fractional)` 全部等于期望值。`camera_band_check` 用 `FAILS=` 大写口径，`RESULT checks=32 FAILS=0`。


### 8.2 必须窗口模式的两套（headless 会挂在 `await RenderingServer.frame_post_draw`）

```
interior_dark_check          INTERIOR_DARK_DONE fails=0      （含 O8 修好）
interior_frame_switch_check  INTERIOR_FRAME_SWITCH_DONE fails=0
```

### 8.3 环境限制（不是回归）

- `title_check` `fails=6`：`T1g`×3 + `T2`×3 都要 `user://` 落盘。本沙箱 `user://`
  （`C:/Users/lyh/AppData/Roaming/Godot/app_userdata/shift/`）**不可写**：
  `FileAccess.open(..., WRITE)` 返回 `err=12`，Godot 自己写日志也一直在报
  `Failed to open log file for writing: user://logs/godot.log`。证据：`lab/_out_uwrite.txt`。
  与本次改动无关（断言的东西是存档落盘）。
- 窗口像素旁路：`house_art_check` C5 / `tile_wire_check` / `npc_era_check` E7 /
  `ending_outro_check` O1,O4 / `scene_bake_check` S11–S12 / `camera_band_check` C3
  在 headless 下会打 `PIXEL_SKIP` 跳过。本轮**只补跑了 `interior_dark_check` 与
  `interior_frame_switch_check`**，这几套的像素证据沿用上一轮（见 §9 风险）。

---

## 9. 风险与还没解决的问题

1. **`CHAR_RADIUS` 11 与 `player.gd` 的 `RADIUS` 14 相差 3px**：碰撞半宽比绘制锚点小，
   贴墙站时脚底视觉会往墙里插 3px（上一版正好相反）。用户若觉得「贴着墙站有点陷进去」，
   这是代价，改回去要同时动渲染，不属于本次口径。
2. **4 扇门（§6）玩家贴门轴走会被柜子挡住**：进屋靠门格中心走没问题（D4 逐 1px 验过），
   但「贴左边摸进去」的玩法在这四扇门上不通。数据没改，等用户决定。
3. **像素层证据没全量刷**：本轮只补了两套窗口门禁；`house_art` / `tile_wire` / `npc_era` /
   `ending_outro` / `scene_bake` 的像素断言还是上一轮的结论。要彻底放心，得开窗口把这
   5 套各跑一遍（单次约 1–3 分钟，headless 批量里现在是 `PIXEL_SKIP`）。
4. **`greybox_check._unexplained_blocks` 的 16px 边界余量**是按 14px 身体写的（14+2），
   现在身体 11px，这个余量偏宽，可能把「真卡点」当边界效应放过。本轮没动它（会改变
   `REACH_OK` 的口径，属于另一件事），建议下一轮改成 `FrameData.CHAR_RADIUS + 2`。
5. **`lab/_door_shot.gd:33` 仍调用已删除的 `in_door_near()`**（白名单外，未改）。
6. `_mdtest/_evidence_test.json` 跑套件时会被写成新内容（证据用例落盘），本轮已用
   `git show HEAD:` 原样还原，没进提交。