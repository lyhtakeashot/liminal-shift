# 任务书 R1b · 老槐接真树贴图 + a5 两人挪出树冠 执行反馈

## ① 改了什么

**代码/数据（白名单内 5 个文件）**

| 文件 | 改动 |
|---|---|
| `scripts/asset_draw.gd` | `SCENE_FILES` 里给 `"a4_2001"`、`"a5_2026"` 各加 `"tree": "assets/village/scene/tree_a3.png"`；顶部注释「A4/A5 没有场景图 → 全走色块降级」改成「只接了槐，河/路/田/井 仍降级」（与事实同步） |
| `data/frames.json` | a5 `label=="老槐"` 的 circle `radius` 160 → 96（唯一 1 行改动，`git diff` = 1 insertion / 1 deletion） |
| `data/npc.json` | a5 两条：`m3 [1920,1664] right`、`w3 [2176,1664] left`（行序 m3 在前），`facing` 与改前逐字一致 |
| `scenes/world/world_a5_2026.tscn` | 重烘（`tools/bake_world_scene.gd -- --frame a5_2026`）：`Prop_老槐_7` = Sprite2D `position=(1952,1760)` `offset=(0,-192)` `centered=false` `texture=tree_a3.png` |
| `lab/_npc_place.py` | 新增 `frame_tree_boxes()` / `tree_blocks()`；`reject_reason()` 加 `trees` 形参；`solve_group()` 传树盒；`ANCHOR_PLAN["a5_2026"]` 组序改 `(("m3","w3"), …)` |

**新增**：`_mdtest/tree_prop_check.gd`（38 条断言，T1/T2/H9 全覆盖）、`docs/FEEDBACK-r1b-tree-exec.md`（本文件）。截图 `lab/_shots/tree_a4.png`、`lab/_shots/tree_a5.png`（1280×720，实机运行，非 headless）。

重烘前 a5：`sprite=409 nodes=709 missing=tree:a5_2026,…`；重烘后：`sprite=410 nodes=707 missing=well:a5_2026,prop_rect:路标:a5_2026`（树不再缺贴图）。**a4 没有重烘**：`scenes/world/*` 只有 `_mdtest/scene_bake_check.gd` 在用，运行期是 `world_view._draw_prop()` 现场画；a4 的旧 tscn 里仍留着 `Trunk_7/Crown_8` 降级节点，游戏里看不到。

## ② 落点方案与理由（本次唯一的判断题）

任务书三条硬约束叠在一起时是**互相打架**的：

1. 两人必须在树冠盒（`1952..2144 × 1568..1760`）之外；
2. 旁听 zone 的 `at` 必须 = 两人中点（H9，≤8px）；
3. `facing` 保持原样（`w3=left`、`m3=right`）。

而上游 `_mdtest/hearsay_check.gd:19-34` 的 `const ZONES` 是**手写硬编码表**，第 32 行写着 `{"frame":"a5_2026","who":"路口","at":[2048,1664],"r":96}`，它**不读 `frames.json` 的 at**。也就是说：只要把 zone 的 `at` 挪走，`hearsay_check` 必红（实测改成 `[1984,1728]` 时 `hearsay_check` 报 `FAIL 超标 zone 恰好 1 条（实际 2）`，a5/路口 掉出 OK 列表），而该文件、`assets/**` 都不在我白名单内。

**所以取「中点不动」这个方向：让两人对称站到树冠东西两侧，中点恰好还是岛心 (2048,1664)。**

```
            a5_2026 环岛（岛 r=160，岛心 = 老槐圆心 = zone 圆心）
  1888      1952        2048        2144      2208
    |         |-----------|-----------|         |
    |         |   老槐树冠 192×192     |         |
    |  [m3]   |  (1568..1760)         |  [w3]   |
    | 1920    |                       |  2176   |
    |  right  |       ▲ 玩家(2048,1760) 树干脚下  |  left
    |         |-----------|-----------|         |
    └─ 两人连线中点 = (2048,1664) = zone 圆心，距离 0.0px（阈值 8）
```

落地手法用的是生成器**已有的机制**，没有手改坐标：`ANCHOR_PLAN` 的组序 = 谁先拿环扫描里最先命中的格子（同环内 `dx` 升序 → 先西后东），`facings_of()` 再按 x 比较算朝向。把 a5 的组序从 `(("w3","m3"), …)` 换成 `(("m3","w3"), …)`，于是 m3 拿西位（朝右）、w3 拿东位（朝左）——**既保住了 `facing` 逐字不变，也正好是对面而立**。

顺带把中途试过的 `tree_side_hint()`（「树干南侧优先」的环内排序）删了：它会把两人拽到「南尖 + 西侧」的非对称组合上，中点就跑出岛心了。

`lab/_npc_place.py` 的树过滤口径（`tree_blocks`）：只在**树冠盒外扩一格（TILE）范围内**才生效，范围内 `x∈[x0-14, x0+w+14]` 外算「能站」、否则 `y ≥ 树干线+14` 才放行。第一版「盒内/盒北一律硬拒」把 a2_1951 的 w1/w2 从 `(2048,768)/(2048,896)` 错杀成 `(1952,832)/(2144,832)`（a2 老井和老槐同 x=2048，井边落点正好压在槐的 x 带上）——加影响范围门槛后 a1–a4 逐字节回归。

## ③ 门禁结论

| 门 | 结果 | 证据 |
|---|---|---|
| **T1** 贴图接上 | ✅ | `_mdtest/tree_prop_check.gd` `fails=0`（38 条）：两帧 `_prop_tex()` 非 null 且都是 `tree_a3.png`、原生 192×192、`_prop_box` 宽高 192×192、底边 = 树干线 y=1760、radius 都是 96 |
| **T2** a5 两人在前 | ✅ | `lab/_shots/tree_a5.png`：玩家站 `(2048,1760)`（距 zone 圆心 96，正好在圆上 → 字幕已触发），w3/m3 全身可见、一左一右站在树冠外 |
| **T3** a4 变贴图 | ✅ | `lab/_shots/tree_a4.png`：老槐 = `tree_a3.png` 原样（圆冠 + 三个环状叶团 + 棕干 + 椭圆影），不再是大绿圆 |
| **T4** 六套回归 | ⚠️ 5 绿 1 红（红的不归我） | `npc_check 0` / `sort_check 0` / `phasing_check 0` / `hearsay_check 0 warns=0`（改前 1 挂）/ `interior_check ALL PASS` / `scene_bake_check fails=0 checks=3048` / `asset_draw_check fails=0`；**`npc_era_check fails=1`：`E4 m1_a4_2001 mean saturation 0.3075 > 0.30`** |
| **T5** greybox 逐位不变 | ✅ | `solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、`standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`UNEXPLAINED_BLOCKS=0`、`REACH_OK=true`、`TIME_FWD_REACHED=[1,2,3,4]` —— 与任务书给的一字不差 |

**T4 那条红的来源（已定位，不是本次改动引起的）**：`assets/npc/m1_a4_2001.png` 在工作区与 HEAD **逐字节一致**（`git status` 干净），我把三份字节都算了一遍平均饱和度：

```
HEAD    bytes=1294 sat=0.3075  ← 现在，超阈值 0.30
HEAD~1  bytes=1298 sat=0.2917  ← 之前，PASS
HEAD~2  bytes=1298 sat=0.2917
```

HEAD 那笔是**别的会话**的 `ade4531 fix(npc): 男性改短发+深肤色+去胡须`，它把 m1_a4_2001 顶过线 0.008（顺带说：这也是本次 `npc_era_check` 在我第一次跑到 0.29x PASS、第二次变 0.308 FAIL 的原因——不是我的改动，是那份美术重出/重导入）。`assets/**` 和 `_mdtest/npc_era_check.gd` 都不在我白名单，故未动；要么美术侧把那 8 张男性贴图的饱和度压回 0.30 以下，要么把 E4 阈值按新口径重定——请总策划裁。

`scene_bake_check checks=3048` 比任务书基线 3046 多 2 条：a5 重烘后前景层节点种类变了（`Sprite2D 404→405`、`Polygon2D 300→297`，老槐由 trunk+crown 两个节点变成 1 个带贴图的 Sprite2D），而该检查是「每个前景 Sprite2D 两条 S8 断言 / 每个 Polygon2D 一条 S7 断言」的逐节点计数。`fails=0`。

## ④ a5 还剩什么一眼假

1. **zone 圆心 = 树干脚下**。半径 96 的圆整个落在 192px 树冠盒里，玩家**精确站在圆心时会被老槐挡住**（截图特意站 `(2048,1760)`）。这是既有设计（改前色块圆 r=160 更严重），要根治得动 hearsay 的 `at`/`radius` 或改构图，超出本任务书范围。
2. **a4/a5 共用同一张 `tree_a3.png`**：两个年代的老槐长得一模一样，年代差只靠 `world_view` 的 grade 着色区分，没有各出一张。
3. **两人站在环岛最外圈**（离岛边 32px、贴着环道内沿），看起来像「站在马路牙子上说话」。要在岛内更靠里，就得接受中点离开岛心（见 ②），会和 H9 硬编码打架。
4. `_mdtest/npc_era_check.gd:287-298` 的 E7 截图计划里注释「老槐占位圆盖住 w3/m3，玩家须站圆外」**已过期**（锚点本身还可用），该文件不在白名单，留待下一位顺手改。

## ⑤ 给后来人的坑

- **`load_frames()` 会把 `tl.index` 落在 `start_frame`（A5）**，拍 a4 得 `while int(tl.index) > 3: tl.step_time(-1)` 往回倒；写成 `< 3` 会得到两张 a5 截图（本次踩过）。
- **`hearsay_check.gd` 的 ZONES 是硬编码**，改 `frames.json` 的 hearsay `at` 一定要同步它，否则 H9 必红；反过来，如果不想碰这个文件，就得让 NPC 中点落在它的常数上。
- `data/frames.json` 不能整份 `json.dumps(indent=2)` 回写（短整型数组是内联的，往返不是字节一致）；用定点字符串替换 + 断言「锚点全文件恰好出现 1 次」。
- `data/frames.json` **不要用 PowerShell 的 `ConvertFrom-Json` 读**（GBK 解码直接炸），用 python。
- 烘焙出来的 `scenes/world/*.tscn` 每轮都会全量重编号 `unique_id` / `ext_resource` 后缀，`git diff` 两三千行是常态噪声，**不要用文本 diff 审语义**，看 `bake_world_scene.gd` 的 `FRAME …` 统计行。
- PowerShell 里 `cmd /c "\"$g\" … > out 2>&1"` 会因引号逃逸**直接不执行**、只留下旧日志骗人；可用写法是反引号转义内层引号：``cmd /c "`"$g`" --headless --path . -s res://x.gd > lab\_out_x.txt 2>&1"``。
- `lab/_npc_place.py --check` 只报「disk vs calc 不一致的行」——改完一定要跑它，确认**只有 a5 两行**变了，a1–a4 逐字节不动。