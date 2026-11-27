# F3 反馈：剩余美术资产接线 + 完整分类清单

> 签发：lead `docs/PROMPT-fixbatch1-exec.md` §F3。执行：子代理 `f3-assets`，2026-11-27。
> **一句话结论：清单做完了（`美术资产\` 75 张逐张覆盖，25 / 48 / 2 三档），接线 0 个文件 —— 不是「接不上」，是白名单里根本没有装饰物的位置。** 门禁全绿，greybox 基线逐位不变。

---

## 1. 交付物

| 文件 | 状态 | 说明 |
|---|---|---|
| `docs/ART-MAPPING-remain.md` | **新建**（171 行） | 75 张逐张一行：尺寸 / 32 整除 / 主色 / 主色占比 / **暖色占比** / 用途 / 判定要点；三档总表；§4 接线结论与补丁提案；§6 与 `ART-GAP-A4A5.md` 的关系 |
| `_mdtest/asset_draw_check.gd` | **只加不改** | 新增 `_check_f3_remain()` + 3 个 helper，`_run()` 里加一行调用；**既有断言一字未动** |
| `docs/FEEDBACK-fixbatch1-F3.md` | 新建 | 本文件 |
| `lab/f3_shots/*.png` | 证据（不入库） | 见 §4；总览图 `contact.png`（75 张拼版）、`lab/f3_files.json`（75 路径有序清单） |

**`scripts/asset_draw.gd` 最终没有改。** 本来准备在里面加一段「图集禁接」的注释，但断言已经把这条禁令钉成可执行的（见 §5），再加注释就是重复，少改一个文件少一份 review 成本。`assets/village/**` 也一个字没动 —— 本批没往工程里放任何新贴图。

## 2. 为什么接线 0 个：三条硬约束，缺一不可

1. **没有绘制入口。** 装饰 circle 的贴图只有一条路：`scripts/world_view.gd` 的 `_prop_tex()`，全文只有两个分支 ——
   `label.find("槐") >= 0 → scene_tex(frame_id, "tree")`、`label.find("井") >= 0 → scene_tex(frame_id, "well")`，
   **其它任何 label 一律 `return null`，回退成色块**。`scripts/world_view.gd` 不在 F3 白名单。
2. **没有数据位置。** `frames.json` 每帧只有两个 circle：老井 `(2048,832)`、老槐 `(2048,1664)`。
   **没有第三个装饰 circle** ⇒ 就算分派加好了，没有 circle 也没有东西可画。`frames.json` 在本批禁令内。
3. **没有道具注册表。** `scripts/asset_draw.gd` 的 `manifest()` 读 `_ref/art/_assets_a1a3/_a1a3_assets.json`（91 条 props），
   那份 JSON 也不在白名单 ⇒ 新增 props 条目这条道同样走不通。

`asset_draw.gd` 里白名单内能碰、且**已被消费**的槽只有三个：`tree` / `well` / `dam`。其中
`dam` 是 1976 的水利设施、`well` 在 A1–A3 各有 per-era 定稿皮，**只剩老槐**这一个槽可以讨论。

## 3. 唯一候选（老槐）的试接与判定：不接

把 `a1` 的 `tree` 临时指向 `美术资产/树/tree.png`，窗口模式出图后回滚（代码里没留任何痕迹）：

- 接前：`lab/f3_shots/before_a1_tree.png`
- 试接：`lab/f3_shots/probe_a1_tree.png`
- 同机位左右对比：`lab/f3_shots/cmp_a1_tree.png`

四条判据，任意一条就够否决：

1. **画法不同源**：它的叶簇是抖动混色笔触，本项目是平涂 + 低饱和；摆在 A2/A3 已交付的老槐旁边像两个画师。
2. **没有落地暗影椭圆**：本项目每棵树都有，缺了会「浮」在地面上。
3. **尺寸撑不起三档**：老槐在 A1–A5 的 circle 半径是 `32 / 64 / 96 / 96 / 96`，需要 64/128/192 宽；源图只有 96×128 ⇒ A1 要 0.67× 非整数降采样（像素会糊），A4/A5 要放大 1.5×（更糊）。
4. **一换就是五个年代**：`SCENE_FILES` 的 `tree` 是按帧配的，但 `美术资产\树\` 只有两张，无法给 A1–A5 各配一张 per-era 皮；而老槐是叙事地标（A1–A5 每帧都在同一坐标），不能被一张非 per-era 的资产统一改皮。

⇒ `树/tree.png`、`树/Redtree8.png` 两张都进**第三档**（`Redtree8` 是粉红樱花树，1976–2026 的北方村庄没有樱花季）。

## 4. 三档结论（75 张，数字全部实测）

| 档 | 含义 | 张数 |
|---|---|---|
| 一档 | 单件、32 整除、暖色占比高 ⇒ 可直接当贴图 | **25**（主角 2 + 家具单件 23） |
| 二档 | 图集 / 需切图重排 / 尺寸对不上 ⇒ 现阶段不许硬接 | **48**（地皮 3 + 家具图集 32 + 房屋 13） |
| 三档 | 风格不兼容 ⇒ 本项目没有它的位置 | **2**（两张树） |

一档 25 张里**只有 `Sprite-主角-Sheet-64.png` 已接线**（`scripts/player.gd:41`）；23 张家具单件**一张都没接**。
色相分档有量化依据：23 张单件「暖色占比」中位数 **84%**（区间 0–91%），`地皮` 三张只有 **3% / 9% / 28%** —— 差一个数量级，这才是「贴上去整屏花」的量化原因，不是目测感觉。

## 5. 门禁数字

### 5.1 A1：`asset_draw_check` —— `fails=0`，新增 6 条断言全 PASS

```
PASS 美术资产\ 下 PNG == 75 张（实际 75）
PASS 一档 25 == 主角 2 + 家具单件 23
PASS 一档单件全部 32 整除（不合 0 张）
PASS SCENE_FILES/SHARED_SCENE/TILE_FILES 不含美术资产路径（图集禁令）
PASS 老槐 A1–A5 五帧都有 scene 贴图（5/5）
PASS A4/A5 的井仍无贴图（未偷偷补皮）
ASSET_DRAW_CHECK_DONE fails=0
```

这 6 条把本文件的结论钉成机器可查的：**以后谁把蓝绿图集塞进 `SCENE_FILES` / `TILE_FILES`，这条检查会直接红**；
「A4/A5 的井没偷偷补皮」与 `_mdtest/tree_prop_check.gd:184` 的口径一致（那条断言不在白名单，不能改，这里另立一条同口径的）。

### 5.2 A1：`scene_bake_check` —— `fails=0 checks=3048`（数字不变）

```
SCENE_BAKE_CHECK_DONE fails=0 checks=3048
```

### 5.3 A2：六套 + 5 套附加，全绿

| 套 | 关键行 |
|---|---|
| `greybox_check` | `REACH_OK=true`、`UNEXPLAINED_BLOCKS=0`、`HOTSPOTS_OK=true`、`WALL_BLOCKED=true` |
| `camera_check` | `CAMERA_CHECK_DONE fails=0` |
| `display_check` | 值全对（`CONTENT_SCALE_MODE=1`、`ASPECT=1`、`SIZE=(1280,720)`、`默认纹理过滤=0`、`STRETCH_SCALE_MODE=0`），无 FAIL 行 |
| `hud_layout_check` | `HUD_CHECK_DONE fails=0` |
| `sort_check` | `SORT_CHECK_DONE fails=0` |
| `asset_draw_check` | `fails=0`（见 5.1） |
| `npc_check` | `NPC_CHECK_DONE fails=0` |
| `phasing_check` | `PHASING_CHECK_DONE fails=0 warns=0` |
| `scene_bake_check` | `fails=0 checks=3048` |
| `interior_check` | `RESULT: ALL PASS` |
| `tree_prop_check` | `TREE_PROP_CHECK_DONE fails=0` |
| `house_art_check` | `checks=99 fails=0` |
| `tile_wire_check` | `fails=0 gaps=0 checks=16` |

### 5.4 A2：greybox 基线 —— 逐位不变

```
FRAME[0] a1_1926 year=1926 solids=238 hotspots=10
FRAME[1] a2_1951 year=1951 solids=299 hotspots=11
FRAME[2] a3_1976 year=1976 solids=379 hotspots=13
FRAME[3] a4_2001 year=2001 solids=649 hotspots=12
FRAME[4] a5_2026 year=2026 solids=834 hotspots=8
REACH_MAP={ "standable": 15101, "to_a5": 13613, "blocked_at_step": [145, 155, 793, 395], "band_total": 288, "band_full": 288, "band_ratio": "100%", "ratio": "90%" }
SPACE_MOVE_DX=40.0 (期望 40)
WALL_STOP_Y=880.0 (磨坊南墙前，期望 864~880)
```

`solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、`standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`band_total=288`、`SPACE_MOVE_DX=40`、`WALL_STOP_Y=880` —— **与任务书基线逐位相同**。

> 关于「改过 assets 必须先 `--import`」：本批**没有往 `assets/**` 写任何文件**（0 张新贴图），所以导入缓存不存在失配；上面的检查都是在当前工作区直接跑的，数字与基线一致也反证了这一点。

## 6. 发现的真问题（比接线本身重要）

1. **两个「数量」都是把 `.import` 算进去了，虚高整整一倍。**
   - 「`_classmate` 已接 168 个道具」→ 实际 `assets/village/_classmate/` 只有 **84 张 PNG**（`props/` 39 + `props/_variants/` 45），84×2=168 正是含 `.import` 的文件数。
   - 「`美术资产\` 还有约 150 个源文件」→ 实际 **75 张 PNG**（75×2=150）。
2. **那 84 张里只有 7 条真进了 manifest**（`baizhuo_1x1`/`cantang_3x1`/`changzhuo_2x1`/`gui_1x1`/`hongzhuo_1x1`/`shuzhuo_1x1_top`/`xiaozhuo_1x1`）。**其余 32 张躺在磁盘上没有任何代码引用** —— 「已接」这个说法只对 7 条成立。
3. **一档那 23 张家具单件是全新的、完全未使用的素材**：与项目现有三个道具池（`assets/village/props/` 91 张、`_classmate/props/` 39 张、`_variants/` 45 张）**逐像素比对 0 命中**。所以它们不是「已落盘那批的原件」，是另一批货。要么给 manifest 加条目接上，要么删掉省死重 —— 两条路都超出 F3 白名单。
4. **F3 任务书本身有一处设计矛盾（下批务必先改）**：要求「把装饰物接进游戏」，但白名单同时排除了**唯一的绘制入口**（`scripts/world_view.gd` 的 `_prop_tex`）、**唯一的数据位**（`frames.json` 的 circle）、**唯一的注册表**（manifest）。三者缺一，装饰物就只能停在磁盘上。下批若要真接，白名单至少要加 `world_view.gd` + `frames.json`（允许往某帧加一个装饰 circle），否则**任务不可完成，不是执行不力**。
5. **`docs/ART-GAP-A4A5.md` 的 B 组缺口与这些文件无关**：它要的 `tree_a4`(160×160)/`tree_a5`(192×192)/`well_old_a4`(64×64)/`well_old_a5`(96×96)/`road_a4_tiles`/`ground_a5_tiles` 在 `美术资产\` 里一张都没有，**不能拿这些文件去凑**（尺寸和画风两处都不对）。A4/A5 的美术缺口仍须重新出图。

## 7. 明确没做的部分

- **接线：0 个文件。** 这是结论，不是遗漏 —— 理由见 §2/§3，可执行补丁提案见 `docs/ART-MAPPING-remain.md` §4。
- **A3「每批接线的接前/接后截图」**：只有一批候选（老槐），已出 `before_a1_tree.png` / `probe_a1_tree.png` / `cmp_a1_tree.png` 三张；因为判定不接，没有第二批。
- **没有改动** `scripts/asset_draw.gd`、`data/frames.json`、`scripts/house_shape.gd`、`assets/**`、`scripts/world_view.gd`、`_ref/art/_assets_a1a3/_a1a3_assets.json`。
- **没有处理** `_classmate/` 那 32 张闲置道具，也没有给 23 张家具单件补 manifest 条目（manifest 不在白名单）。
- **没有** 尝试把图集切图后接入：图集禁令是任务书明文，且切图后仍需第 2/3 条硬约束（数据位 + 注册表）。