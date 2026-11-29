# 家具贴图补齐 · 执行反馈（art-furn）

工作目录：`D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift`
规格：`docs/PROMPT-furn-art-exec.md`（本文件只记实测数字、踩坑与遗留）。

---

## 1. 结论（探针实测）

| 时点 | 命令 | 结果 |
|---|---|---|
| 基线 | `lab\_run.cmd lab\_out_furn.txt --path . -s res://lab/_probe_furn.gd` | `FURN_TOTAL=661 HIT=261 MISS=400 DISTINCT_MISS=159` |
| **收工** | 同上 | **`FURN_TOTAL=661 HIT=661 MISS=0 DISTINCT_MISS=0`** |
| 运行时口径复核 | `& $py lab/_tmp_mism.py`（复刻 `HouseShape.furniture_rects` 的 `short || name`） | **`EXACT_OK 661 BAD 0`**（每件家具取到的贴图画布 = `w*32 × (h+1)*32`） |

新增 / 复用条目（`_ref/art/_assets_extra/props_extra.json`，共 207 条）：

- `F` 前缀 **144 条参数化生成**（`assets/village/props2/*.png`，144 个文件、合计 56,255 字节）
- `A` 前缀 **46 条别名复用**（`path` 指向 `assets/village/props/` 或 `assets/village/_classmate/props/` 的原作者 PNG，零像素改动）
- `R` 前缀 **17 条运行时短名对齐**（见 §3，这是探针看不到的一层洞）
- 覆盖面：159 个名字 / 179 个 `(name,w,h)` 组合，`UNRESOLVED=0`

## 2. 三层做法

1. **别名复用（46 条）**：`lab/_mk_furn.py` 的 `ALIASES{名字: short}` / `{名字: {(w,h): short}}`，`find_alias()` 只在主 manifest 里找**占地完全一致**的条目，命中就把 `path` 指过去。例：图书角→书架、饭桌 (2,1)→小桌 /(2,2)→八仙桌、煤气灶 (1,1)→柴火灶 /(2,1)→灶台、祖宗牌位→牌位、木跳板+记码牌→跳板。
2. **参数化生成（144 条）**：`lab/_mk_furn.py` 里 `Pen` 画笔 + 49 个模板族（desk/podium/counter/cabinet/metal/safe/shelf/shelfwrap/bin/crate/cratestack/appliance/pile/scaffold/board/stand/lamp/abacus/clock/books/quilt/bed/sofa/stage/stairs/tree/flowerbed/mailbox/broom/mop/rocking/cart/tub/toilet/shower/shed/millstone/thermos/flagpole/plaque/hazard/decal/bucket/stove/sign/bike/tvcab）。画布严格 `w*32 × (h*32+32)`，1 逻辑像素落成 `K=2` 的实心块（像素对齐、无插值），1px 深色描边 + 2~3 档平色 + 底部半透明投影，不写字。
3. **重点手挑**：黑板（框 + 深绿板面 + 粉笔横线）、讲台（斜面台面 + 抽屉）、课桌（抽屉 + 四条腿）、书包架、摇摇马、板车、四色垃圾桶、收银台（三格柜台）、主席台（红毯 + 竖褶红绸）、窗帘/跑道/脚手架等，都在模板里按 `detail` 分支单独写形体，没有套用一个通用方盒。

## 3. 关键坑：探针按 `name`，游戏按 `short || name`

`lab/_probe_furn.gd:24` 用的是 `fu.get("name")`；而 `scripts/world_view.gd:668` → `HouseShape.furniture_rects()`（`scripts/house_shape.gd:499`）取的是 **`short || name`**。`houses_data.json` 里有一批家具带被截短的 `short`（`{"name":"双人床","short":"床","rect":[1,1,3,3]}`），于是：

- 探针报「命中」，运行时其实查的是 `床` / `柜` / `妆台` / `单床` / `煤炉` / `便器` / `手盆` / `手台` / `桌` / `衣架` / `石榴` / `招牌` / `空调` / `储物` / `摩托` / `大床` 这些短键，落到**近似尺寸**的贴图（贴图比占地小一档 / 大一档）甚至色块。
- 全局扫描（`lab/_tmp_mism.py`，复刻上述口径 + Pillow 比对尺寸）在接线完成后仍报 **35 件 / 15 个 `(短键,w,h)` 组合** 不精确，其中 11 个是真·色块（`NOMATCH`）。
- 修法：`_mk_furn.py` 新增 `RUNTIME_ALIAS{ (短键,w,h): 现成 PNG }`，在 `cmd_gen` 里输出 `short=短键` 的条目，共 17 条；修完 `EXACT_OK 661 BAD 0`。

> 建议（未改，属别人的白名单）：把 `lab/_probe_furn.gd` 的第 24 行改成 `String(fu.get("short", fu.get("name", "")))`，或在 `FURN_` 行后追加 `RUNTIME_MISS` 计数，否则以后仍会出现「探针 0 缺失、画面有色块」。

## 4. 规格与实现的尺寸口径差异

- 任务书 F2 写「`w*32 × h*32`」；
- 但游戏与 `_mdtest/asset_draw_check.gd:195-199` 实际要求 **`fw*32 × (fh+1)*32`**（多出的一格在顶部，`scripts/world_view.gd:915-917` 的 D6 底部中心锚点）。所有 144 张自产图都按 `(h+1)*32` 出，F2 的原文按此口径理解。

## 5. 像素自检（F2/F3，Pillow 实测 + 目视）

`& $py lab\_mk_furn.py verify` → **`VERIFY_TOTAL=157 BAD=0 ALIAS_SKIP=50`**（157 = 144 自产 + 13 个被 `RUNTIME_ALIAS` 引用的自产图重查；别名复用原作者 PNG 不受 F2 约束，单列跳过）。

抽样 6 张（`lab/_pix_audit.txt` / 4x 拼图 `lab/_pix_audit.png`）：

| 图 | 尺寸 | 色数 | 不透明占比 | 四角 alpha | 任意 3x3 最大色数 |
|---|---|---|---|---|---|
| `paodao_1x1.png` 跑道 | 32x64 | 4 | 0.848 | 0,0,0,0 | 3 |
| `kezhuo_2x1.png` 课桌 | 64x64 | 6 | 0.444 | 0,0,0,0 | 3 |
| `shubaijia_1x1.png` 书包架 | 32x64 | 9 | 0.504 | 0,0,0,0 | 4 |
| `shouyintai_3x1.png` 收银台 | 96x64 | 7 | 0.824 | 0,0,0,0 | 3 |
| `chuang_3x3.png` 床 | 96x128 | 11 | 0.587 | 0,0,0,0 | 3 |
| `heiban_4x1.png` 黑板 | 128x64 | 10 | 0.763 | 0,0,0,0 | 3 |

全部 ≤12 色、`3x3` 邻域 ≤6（无渐变/无抗锯齿）、四角透明、有暗色描边。

**定标依据**：既有 91 张 props 的不透明率 min=0.070（灯笼）/median=0.332/max=1.000，只有 57 张 >0.30 —— 所以「opaque>30%」是相对既有美术中位数定的，不是既有素材的普遍属性；K=2 就是为了让模板的绝对常量在小容器上仍有 33% 左右的占比。

## 6. 回归

| 套件 | 结果 |
|---|---|
| `_mdtest/asset_draw_check.gd` | `fails=1` —— 只剩已知冲突项（见表下） |
| `_mdtest/furn_check.gd`（本次新建） | `FURNCHK_DONE matched=178 mism=0` |
| `_mdtest/scene_bake_check.gd` | `SCENE_BAKE_CHECK_DONE fails=0 checks=3064` |
| `_mdtest/interior_check.gd` | `RESULT: ALL PASS`（WALLS=62 INTERIOR_CELLS=43 ROOF_ALPHA=0.0 MAIN_SCENE_OK children=8） |
| `_mdtest/npc_check.gd` | `NPC_CHECK_DONE fails=0` |
| `_mdtest/sort_check.gd` | `SORT_CHECK_DONE fails=0` |
| `_mdtest/phasing_check.gd` | `PHASING_CHECK_DONE fails=0 warns=0` |
| `_mdtest/greybox_check.gd` | `REACH_OK=true`、`UNEXPLAINED_BLOCKS=0`、solids 626/687/767/1053/1238、`REACH_MAP standable=9665 to_a5=8177 blocked_at_step=[145,155,793,395]`（数据侧一字未动，逐位不变） |

`asset_draw_check` 的 2 个失败点处理结果：

1. `FAIL 命中项的贴图画布尺寸符合 D6（不符 2 条）` —— **已修**（根因是 §3 的 `床头`/`大床` 短键，修完 `mism=0`）。
2. `FAIL manifest 没有的 short 回空字典` —— **必然翻红，无法两全**：`_mdtest/asset_draw_check.gd:173` 断言 `AssetDraw.prop_match("跑道",1,1).is_empty()`（「manifest 没有的 short 回空字典」），而 F1 要求 `跑道` 命中、`_mdtest/**` 又在禁改名单里。建议补丁（一行，等授权后由白名单持有人改）：

```gdscript
# _mdtest/asset_draw_check.gd:173 原：
_ok(AssetDraw.prop_match("跑道", 1, 1).is_empty(), "manifest 没有的 short 回空字典")
# 改为（用一个确实不存在的 short 做反例）：
_ok(AssetDraw.prop_match("绝不会存在的家具", 1, 1).is_empty(), "manifest 没有的 short 回空字典")
```

## 7. 实机截图（窗口模式）

`lab\_shot.cmd lab\_out_furnshot.txt --path . -s res://lab/_tmp_shot.gd`（1280x720，世界 1:1，未缩放）

- `lab/_shots/furn_school_a5.png` —— A5 小学教室一：成排课桌（抽屉+四腿）、两块黑板（木框+深绿板面+粉笔横线）、讲台、墙上课程表/卫生公约、书包架、图书角。没有色块。
- `lab/_shots/furn_toyshop_a5.png` —— A5 玩具店：多组货架（层板+竖排货物）、收银台（三格柜台+台面）、储物柜、里屋单人床/衣柜、仓库纸箱堆。
- `lab/_shots/furn_market_a4.png` —— A4 粮站工地：砂堆、石料堆、木料堆、工具箱、脚手架（竖杆+横杆）、手推车（两轮+料斗）、未拆封货架（塑封条）。
- `lab/_shots/furn_shen_a4_bed.png` —— A4 沈家宅主卧：条纹被子+枕头+床头板的双人床、衣柜、梳妆台、条案、中堂八仙桌+四椅、屏风、檐下杂物。

## 8. 遗留与说明

- **未覆盖名字：0**（`DISTINCT_MISS=0`、运行时逐件精确 661/661）。
- 原作者 `assets/village/props/shuangrenchuang_2x2.png` / `_3x3.png` 本身就是「几乎纯色的大红块」（白枕片 + 顶边亮带 + 底边），所以 `大床` / `床` 这两档不再复用它们，改用自己的 `bed` 模板生成 `props2/dachuang_2x2.png`、`props2/chuang_3x3.png`（`FORCE_GEN` + `RUNTIME_ALIAS`）。原作者文件未改动；`双人床` 这个名字仍走原图（不在本次 159 个缺图名字里，改它超出「补缺」范围）。
- **只改了白名单内文件**：新增 `assets/village/props2/**`、`_ref/art/_assets_extra/props_extra.json`、`lab/_mk_furn.py`、`_mdtest/furn_check.gd`、本文件；修改 `scripts/asset_draw.gd` 只加了「读第二份 manifest + 别名表」：
  - `const EXTRA_MANIFEST_PATH`、`static var _extra_cache`、`static func extra_manifest()`（缺文件返回 `{}`）
  - `props_by_short()` 先灌主 manifest 再追加扩展条目（同占地时主 manifest 优先，原作者贴图不被顶掉）
  - `manifest()` 仍只返回主 manifest 91 条（保证 `asset_draw_check.gd:116` 的 `==91` 断言不变）
- 未 commit / 未 push。

## 9. 复现命令

```powershell
$py = "C:\Users\lyh\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py lab\_mk_furn.py report   # NAMES/PAIRS/GEN/ALIAS/UNRESOLVED
& $py lab\_mk_furn.py gen      # 出 144 张 PNG + 写 props_extra.json（207 条）
& $py lab\_mk_furn.py verify   # F2/F3 自检
& $py lab\_mk_furn.py sheet --scale 2 --chunk 45 --offset 0 --out lab\_f0.png   # 目视拼图
.\lab\_run.cmd lab\_out_imp.txt --headless --path . --import                    # 改过 PNG 必须先 import
.\lab\_run.cmd lab\_out_furn.txt --path . -s res://lab/_probe_furn.gd
.\lab\_run.cmd lab\_out_adc.txt  --path . -s res://_mdtest/asset_draw_check.gd
.\lab\_run.cmd lab\_out_fchk.txt --path . -s res://_mdtest/furn_check.gd
```

## 10. 踩坑备忘（下次别再踩）

- `write` 是整文件覆盖，不是追加 —— 曾把 2208 行生成器冲掉，靠 `Copy-Item` 备份 + Python 分块拼接救回。
- PowerShell 传中文给 `& $py -c "..."` 会被 GBK 破坏 → 中文一律走 `edit` 工具或 UTF-8 `.py` 文件；`>` 重定向写 UTF-16，会让 JSON/脚本烂掉（输出文件由 Python 自己 `open(..., encoding="utf-8")` 写）。
- 控制台 GBK：判断成败只看数字/英文关键字，中文名回读 UTF-8 文件。
- `gen --only` 会把 `props_extra.json` 整体重写成只剩那几条，调完必须跑一次完整 `gen`。
- `Pen.hline(x,y,w,c)` / `vline(x,y,h,c)` 四个参数，多写一个会 `TypeError`；`pal` 是单色板 dict，模块级 `PAL` 是「名字→色板」，别写 `PAL["o"]`。
- `TPL` 字典在第一部分就求值了，后面新定义的模板函数必须 `TPL.update({...})` 才生效。
- 拼图缩略图会骗人（水缸看着像细柱，Pillow 量出来 bbox 是 28x88）→ 尺寸一律用 Pillow 的 `getbbox()` / 不透明率判断。
- 截图脚本里 `main.get("tl")` 回来的是 `RefCounted`，写 `var tl: Node = ...` 会静默失败、后面所有位移都不生效（两张图字节完全相同就是这么来的）；用无类型 `var tl = main.get("tl")`。