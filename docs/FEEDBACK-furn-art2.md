# furn-art2 交付反馈（2026-11-30）

任务书：`docs/PROMPT-furn-art2-exec.md`　执行者：furn-art2

**结论**：`assets/village/props2/` 下 144 张家具贴图全部补上 1px 材质细节层（合计 31,715 个像素、
占不透明像素 9.8%），尺寸/文件名/色板体系**零改动**；小学那 10 种已重做并实机 6× 验收；
四条门禁 + 场景烘焙全绿（原始输出见 §5），已按 §5 姿势重新导入并在窗口模式下截图。

---

## 1. 做法（先说一个必须先知道的发现）

**磁盘上这批 props2 png 与 `lab/_mk_furn.py` 里的 `PAL` 不是同一套颜色。**

| | 木系五档 |
|---|---|
| 磁盘 png 实测 | `#392A16` `#5A4226` `#7C5E3B` `#997344` `#BA9659` |
| `lab/_mk_furn.py:43` 的 PAL.wood | `#3D2B14` `#5F4423` `#836038` `#A2763F` `#E0BD76` |

`git log -S'392A16' --all` 全库零命中 ⇒ 这批 png 不是当前版本脚本产出的。所以

- 走 `gen` 重画 = **144 张整体换色**（等于顺手做了一次全局调色板迁移），而用户要的是「补结构线」；
- 而且 `gen` 会整份重写 `_ref/art/_assets_extra/props_extra.json`（不在白名单，带 `--only` 还会裁条目）。

**⇒ 改走「以磁盘 png 为底、叠加 1px 细节层」**：`PAL` 内的既有色阶一律不动，只增加
同色系深浅档（任务书 §2 允许的 8~12%）与既有的深/亮档，颜色除细节笔画外逐字节不变。

另外 K=2 的几何**保留**：实测把 `K=1` 后 `draw_one` 出的家具只有一半大（模板里大量绝对像素
常量），想上原生 32px 密度就得重写全部 41 个模板，风险与工时都不划算。观感问题（「2px 块」）
改由细节通道的 `refine_alpha` 做 1px 阶梯化解决。

新增/改动的工具（全在 `lab/`）：

| 文件 | 作用 |
|---|---|
| `lab/_furn2_detail.py` | 细节通道本体：连通域分析 + 按材质分派 + `palette_guard` |
| `lab/_furn2_regen.py` | 施加器：读盘→叠加→原位覆盖；sha256 清单防二次叠加；`--dry/--render/--force` |
| `lab/_mk_furn.py` | 新增 `detail` 子命令（`python lab/_mk_furn.py detail [--only 课桌,黑板]`），只做入口、不动 `gen` |
| `lab/_furn2_pad_niche.py` | 孤儿件 `niche_1x4.png` 顶部补 32px 透明（幂等） |
| `lab/_furn2_stat.py` | 逐件统计「相对 HEAD 改了多少像素」，写 `lab/_shots/f2_stat.txt` |
| `lab/_furn2_import.py` | §5 重导入姿势（临时 png 触发重扫），`--shoot` 顺带窗口截图 |
| `lab/_furn2_sheet.py` / `_furn2_cmp.py` / `_furn2_crop.py` / `_furn2_diff.py` | 检查用拼图、改前后对照、放大裁块、像素级 diff |

---

## 2. 每种材质画了什么

| 材质 | 件数 | 追加的元素 | 触发门槛 | 踩过的坑（都已修） |
|---|---|---|---|---|
| wood/lac（木、漆） | 75 | 2~3 条**板缝**（沿长边、间距 5~9px 不等）+ 2~4 条 2~4px **短木纹** + 每 250px² 一个 1px **木节** + 横向大面**受光上沿** | 连通域面积 ≥60、短边 ≥4 | ①木节用两档暗会像破洞→改一档；②受光边每条连通域都画→荣誉榜红柱变成一片划痕→改成只给**横向且面积≥200**的面画上沿；③色相穿越：黑板暗蓝灰 `#2E323E` 被当成木框的「暗档」，`diff` 抓到 `#2E323E -> #5A4226 n=94` → 加 `same_hue()`（RGB 方向余弦 ≥0.99 + 单调性） |
| metal（金属） | 29 | 1px **竖向高光**（偏冷、靠左 1/4 处）+ 1px **暗面** + 铰链位置的短横线 | 面积 ≥50、短边 ≥4、**solidity ≥0.55** | 自行车斜管是细长斜块，沿 `vspan` 画高光线会连成 45° 同色斜串，`_pxaudit` 的 b2 判据直接爆（2 件 `diag_px`）→ `solidity` 门槛只留给金属 |
| cloth（布/被/旗） | 28 | 1~2 条**折痕**（横或竖、只在面上不碰轮廓）+ 受光上沿 | 面积 ≥80 | 被子是「上被下床」两块，折痕只画在上层 |
| stone（石/砖/陶） | 10 | 1~2 条 **石缝** + 少量 1px 麻点 | 面积 ≥80、短边 ≥4 | 单行区域 `randrange(29,29)` 崩过 → 加 `pw/ph<4` 守卫 |
| dark（黑板面） | 1 | **粉笔擦痕**（横向 3~6px 浅灰短划，沿黑板面高度三分之一处两条） | 面积 ≥400、且占画布 ≥55% | 共用木料通道时黑板面会被打上木板缝（黑板不该有）→ 深色大面分流到 `det_dark`；`area>=0.55*pw*ph` 是为了不碰 1px 描边环（环的填充率只有 0.09） |
| cinder（煤渣跑道） | 1 | **连续分道线**（水平固定行、贯穿砖红面全宽）+ 9 条 2~4px 深色短划 + 7 个暗点 + 4 个亮点 | 取最大面 | 见 §3.1，跑了三轮 |
| paper（白纸/课程表） | — | **不加**（见 §3.3） | — | 试过竖折痕：灰底衬布也满足「浅+无彩度」，被一起折了，课程表凭空多出两条网格线 + 一条戳出画框的竖线 → 已回退 |

「同色系深浅」取值顺序：先用图内**已存在**的同色系档（`tone()`），取不到才用 `shade()` 合成
8~12%；每张图最后跑 `palette_guard`，把用量低于审计阈值（`max(6, opaque*0.005)`）的新颜色
吸附到最近的高频色 —— 这是 `aa_px=0` 的保证。

---

## 3. 小学那批：逐件改了什么

统计口径：`lab/_furn2_stat.py`，即「相对 `git show HEAD:` 的改前图，逐像素比较」。

| 文件 | 尺寸 | 改了 | 占比 | 加了什么 |
|---|---|---|---|---|
| `paodao_1x1.png` | 32×64 | 609 | 30.8% | 去砖缝（描边还原成底色 + 左右留白填平）+ 贯穿全宽的水平分道线 + 白虚线 + 煤渣颗粒 |
| `jiangtai_4x1.png` | 128×64 | 567 | 15.5% | 台面 2 条板缝 + 木纹 + 3 个木节 + 受光上沿；柜体上部同样处理 |
| `changdeng_wide_3x1.png` | 96×64 | 428 | 17.4% | 凳面板缝 + 短木纹 + 木节；横撑一条受光边 |
| `kezhuo_2x1.png` | 64×64 | 185 | 11.5% | 桌面 2 条板缝 + 4 条木纹 + 木节 + 桌沿受光边；抽屉面板横向板缝 |
| `heiban_4x1.png` | 128×64 | 179 | 3.1% | 木框竖向板缝 4 条（左右框各 2）+ 木节；黑板面改粉笔擦痕（原先是被误画木板缝） |
| `xuanchuanlan_1x3.png` | 32×128 | 174 | 11.8% | 竖框板缝 + 木纹 + 受光边 |
| `rongyubang_1x3.png` | 32×128 | 119 | 7.7% | 红柱板缝（横向）+ 框的竖缝；**不再**给每段碎片画受光边 |
| `gonggaoban_1x2.png` | 32×96 | 91 | 7.9% | 木框板缝 + 木纹（公告板与宣传栏是同模板不同尺寸，处理一致） |
| `shubaijia_1x1.png` | 32×64 | 27 | 2.7% | 层板下的 1px 阴影、侧框板缝 |
| `shubaijia_1x2.png` | 32×96 | 15 | 0.9% | 同上（层板窄、可画的面少） |
| `kechengbiao_2x1.png` | 64×64 | 14 | 0.6% | 只动了木框（竖缝 + 木节）；**白纸刻意不加板缝**，见 §3.3 |
| `saoba_1x1.png` | 32×64 | 2 | 0.2% | 只有描边阶梯化；**刷毛没动**，见 §3.2 |

其余三件（讲义筐=箩筐、图书角=书架、花篮=花盆）走 `ALIASES` 复用
`assets/village/props/` 的原作者手绘件，**不在 props2、一行没碰**。

### 3.1 跑道（56 处引用，最扎眼的那张）

`_ref/houses/houses_data.json` 里 56 条「跑道」全是 1x1、`rect` 落在**同一 y 的连续横排**
（`[7,21,1,1] [8,21,1,1] …`），是体育场椭圆的一段段直道。所以：

1. 分道线必须**水平**（固定 `y0+9`、贯穿砖红面全宽）——第一版画成竖线，拼起来是一根根孤立白柱；
2. 但拼起来是**一堵红砖墙**：每块自带 1px 深色描边 + 左右各 2px 透明留白，缝里透出草地。
   跑道是一整条面，所以把描边整圈还原成底色、左右留白填平（纵向 2px 不动，那是贴地阴影）；
3. 颗粒密度按实机 6× 观感定：9 条短划 + 7 个暗点 + 4 个亮点，少了读起来还是「一块红」。

采样描边色有个坑：不能用 `px[r.x0, y_mid]`（那是面自己的像素，永远 == 底色，第一版就是这个
bug 导致 detail=0），要从 x=0 开始找该行**第一个**不透明像素。

### 3.2 扫把为什么只动了 2 个像素

刷毛是 2px 竖条交替（浅黄/深黄），每个连通域只有 2px 宽，被细节通道的门槛
（短边 ≥4）整体跳过。它本来就不是「大平面纯色块」（13 色 + 竖条），所以我判断不值得为它
放宽门槛（放宽的后果是给它刷毛加横划，反而把刷毛画糊）。如果验收要求它必须变，
请告诉我，我按「刷毛根部加 1px 阴影」单独做一版。

### 3.3 白纸为什么不加板缝

课程表/公告板上的纸是浅色且几乎无彩度，按任务书「纸：1~2 条折痕或内收 1px 阴影」我给纸
加了竖折痕，实测**变脏**：图里的灰底衬布同样满足「浅+无彩度」，被一起折了，结果课程表凭空
多出两条网格线，还有一条竖线戳出画框。已回退，纸面保持干净，只给木框加纹理。

---

## 4. 其余 132 件（2001/2026 室内件 + 1926–1976 旧件）

按材质自动分派，同一套规则，不需要逐件指定：

| 材质 | 件数 |
|---|---|
| wood/lac | 75 |
| metal | 29 |
| cloth | 28 |
| stone | 10 |
| dark | 1（黑板面） |
| cinder | 1（跑道） |
| **合计** | **144** |

全量统计：`FURN2_STAT files=144 changed_px=31715 opaque_px=323570 (9.8%)`。
明细逐件表在 `lab/_shots/f2_stat.txt`（跑 `python lab/_furn2_stat.py --out lab/_shots/f2_stat.txt` 可随时重算）。

---

## 5. 四条门禁 + 场景烘焙（原始输出，逐字）

```
$ python lab/_pxaudit.py --scope props2
PX_AUDIT_DONE files=145 bad_files=0 bad_px=0 aa_px=0 diag_px=0 size_bad=0

$ cmd /c "call ""<godot>"" --headless --path . -s res://_mdtest/furn_check.gd > lab\_out_furn_check.txt 2>&1"
FURNCHK_DONE matched=176 mism=0

$ … -s res://_mdtest/house_art_check.gd …
HOUSE_ART_CHECK_DONE checks=99 fails=0

$ … -s res://_mdtest/asset_draw_check.gd …
ASSET_DRAW_CHECK_DONE fails=0

$ … -s res://_mdtest/scene_bake_check.gd …
SCENE_BAKE_CHECK_DONE fails=0 checks=3612
```

> 注 1：任务书 §4 写的 `lab/_pxaudit.py assets/village/props2` 会报
> `unrecognized arguments`，实际参数是 `--scope props2`。
> 注 2：`files=145` 比 144 多一张，多的是孤儿件 `niche_1x4.png`（见 §7.1）。
> 注 3：这四条是**最终版**（跑道加密、课程表回退之后）重跑的输出；四条全绿之后我没有再改过任何 png。

---

## 6. §5 重导入姿势 + 实机截图

**坑复现**：只跑 `--import` 时，改过的 png **不会重新导入**。判据是改完后窗口截图的 sha256
与上一张完全相同（`88fb317d…`）—— 游戏里看到的还是旧贴图。

**可用姿势**（已封装 `lab/_furn2_import.py`）：

```
放一张临时 png（zzz_reimport_probe_1x1.png）到 props2
→ godot --headless --import
→ 删掉临时 png 和它的 .import
→ godot --headless --import        # 这一次才会把改过的 png 全部重扫
→ (--shoot) 窗口模式跑 lab/_furn2_shot.gd 截图
```

跑完的输出：`IMPORT_POSE rc_pass1=0 rc_pass2=0 log=lab\_out_import_pose.txt`。
（日志末尾会有 `Cannot save file '…/editor_settings-4.7.tres'` —— 那是沙箱不让写 Godot 安装目录的
编辑器设置，与导入无关，rc 是 0。）

### 四张截图（都在 `lab/_shots/`）

| 文件 | 内容 |
|---|---|
| `furn2_school_desks.png` | 小学教室全景，1280×720，实机窗口渲染（a5 右上角那栋） |
| `furn2_zoom_kezhuo.png` | 同上的课桌 **6×** 放大（900×690），看桌面板缝/木纹/木节/受光边 |
| `furn2_zoom_paodao.png` | 跑道 **6×** 放大（1050×540），看连续分道线 + 煤渣颗粒，且不再有砖缝 |
| `furn2_shen_bed.png` | 沈家 a5 卧房，1280×720，双人床被子上的折痕 + 床头柜/衣柜纹理 |

另有 `furn2_class_a/b/c.png`、`furn2_track.png`、`furn2_shen_hall.png`、`furn2_market.png`、
`furn2_toyshop.png` 同一批实机图，以及改前/改后对照 `f2_school_cmp.png`（12 件并排，
左改前右改后，5×）。

截图探针 `lab/_furn2_shot.gd` **没有进提交**（白名单只给 `lab/_*.py`），做法是：
实例化 `res://scenes/main.tscn` → 把 `tl.char_pos` / `main.player.position` 设到目标格 →
等 12 帧让 `CameraRig` 跟上（`FOLLOW=9.0`）→ `root.get_texture().get_image().save_png(...)`。
去掉 `--headless` 即可，不需要额外权限。

---

## 7. 两个需要你拍板的决定

### 7.1 `niche_1x4.png`：补了 32px 透明

它是**基线里唯一一个 size_bad**：实测 32×128，而文件名约定 1x4 应是 32×160。它不在
`props_extra.json`（207 条里没有）、`scripts/`、`data/`、`scenes/`、`_ref/art/` 全库 grep 不到
任何引用 —— 是 `lab/_mk_niche.py` 留下的孤儿件。

我**没有删它**（删文件不在白名单精神里、也怕有引用没搜到），而是用
`lab/_furn2_pad_niche.py` 在顶部补 32px 透明，让它符合 `w*32 × (h*32+32)` 约定，
从而拿到 `bad_files=0 / size_bad=0`。如果你更想直接删掉，说一声，删掉后门禁一样是 0。

### 7.2 扫把没动（见 §3.2）

需要的话我单独补一版。

---

## 8. 改动范围（白名单自查）

只动了这三处：

- `assets/village/props2/**`（144 张 png + 1 张 niche 补高）
- `lab/_mk_furn.py`（新增 `detail` 子命令，`gen` 一行没改）、`lab/_furn2_*.py`（新建 8 个）
- `docs/FEEDBACK-furn-art2.md`（本文件）

`git status --short` 里除上述之外没有别的改动：`scripts/`、`data/`、`scenes/`、`project.godot`、
`_ref/houses/`、`assets/village/props|scene|npc/`、`_mdtest/` 全部干净（`lab/_shots/`、`lab/_out_*.txt`
是 gitignore 的临时产物）。没有 push。