# 任务：家具贴图「像素画质感」重做（furn-art2）

> 签发：lead（2026-11-30 18:40）　执行：subagent `furn-art2`
> 背景：用户实测指出「a5 右上角那栋（小学）的家具画风和精度都不符合要求，是纯粹的色块而不是像素画，精度看上去也不是 32px」，
> 并明确授权「如果有需要就将家具这一批全部重新生成」。
> 现有家具是 `lab/_mk_furn.py` 参数化生成的：尺寸对、无抗锯齿、有 1px 描边和 2~3 阶平色，**但缺少像素画的信息密度**
> —— 大平面是纯色，靠外轮廓和一条浅色线撑场面；1×1 的 `paodao_1x1.png`（跑道，全项目出现 56 次）几乎就是一块纯红。

## 1. 目标（只做一件事）

把 `assets/village/props2/*.png`（144 张，F 前缀参数化生成件）画成**真正像像素画**的家具：
有木纹/板缝/金属高光/布料褶皱之类的**结构线**，而不是「2 块平色 + 1 条亮边」。

**不动的东西**（改了就是事故）：
- 文件尺寸必须仍是 `w*32 × h*32`（`h` 含向上溢出的 32px，即实际高度 `h*32+32`，与现在**逐字节一致**的尺寸规则）；
- 画布之外透明；只允许整块 0 或 255 的 alpha，**不允许半透明过渡**；
- 颜色必须落回世界调色板（低饱和土色系，参考 `assets/village/props/*.png` 的原作者色彩；**禁止荧光色、禁止渐变**）；
- 文件名、`short`、`w/h`、在 `_ref/art/_assets_extra/props_extra.json` 里的条目一律不许改（改了运行时找不到图）。

## 2. 优先级（按用户实际能看到的面）

1. **小学（`school`）的 11 种**：课桌 2×1（48 件）、跑道 1×1（56 件）、黑板 4×1（4）、讲台 4×1（4）、课程表 2×1（4）、讲义筐 1×1（4）、长凳 3×1（4）、图书角 1×2（3）、书包架 1×2（3）、荣誉榜 1×3（2）、宣传栏 1×3（1）、花篮 1×1（2）、扫把 1×1（1）。
2. 其余 2001/2026 室内件（沈家 `shen_a4`/`shen_a5`、超市 `market`、玩具店 `toyshop`）。
3. 1926–1976 的旧件**只做「明显是大平面」的那几个**，别为了统一而全量重画（时间不够，且旧件是原作者贴图，改动风险高）。

## 3. 手法（建议，不强制）

- 大平面（桌面/台面/柜面）：加 2~3 条**同色系深/浅 8~12% 的横向板缝**，间距 6~10px，不要等距到像梳子。
- 木质：在板缝之间点 3~6 个 1~2px 的木节/纹理短划，同一块家具内不要重复同一个花样。
- 金属（热水器/垃圾桶/铁架）：加 1px 高光竖线 + 1px 暗面，不要用纯灰，往冷色偏。
- 布/纸（课程表/荣誉榜/旗）：加 1~2 条折痕或边缘内收 1px 的阴影，保持文字块是实心。
- **跑道 1×1 单独处理**：不要整块红，做成「煤渣跑道」——底色偏砖红，叠 3~5 个稀疏的深色点 + 一条 1px 的浅色分道线（分道线要按规定落在某一侧，平铺时能连成线，别做成对称十字）。
- 所有描边仍是 1px，颜色用比主色暗 25% 的同色系（不要用纯黑）。

## 4. 验收（你自己跑，全过才算交付）

```powershell
$g='D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe'
# 1) 像素规范：不许抗锯齿、不许 2px 台阶、尺寸必须是 32 的整数倍
C:\Users\lyh\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe lab\_pxaudit.py assets/village/props2
# 2) 覆盖没退化（661 件全部命中、无尺寸错配）
cmd /c "call ""$g"" --headless --path . -s res://_mdtest/furn_check.gd > lab\_out_furncheck.txt 2>&1"
# 3) 房屋美术尺寸表没破
cmd /c "call ""$g"" --headless --path . -s res://_mdtest/house_art_check.gd > lab\_out_hart.txt 2>&1"
# 4) 绘制层没破
cmd /c "call ""$g"" --headless --path . -s res://_mdtest/asset_draw_check.gd > lab\_out_ad.txt 2>&1"
```

必须全绿：`PX_AUDIT_DONE ... bad_files=0`、`FURNCHK_DONE matched=... mism=0`、`HOUSE_ART_CHECK_DONE fails=0`、`ASSET_DRAW_CHECK_DONE fails=0`。
另外 `cmd /c "call ""$g"" --headless --path . -s res://_mdtest/scene_bake_check.gd > lab\_out_sb.txt 2>&1"` 必须仍是 `checks=3612 fails=0`
（家具不参与烘焙，这个数变了说明你动到了不该动的东西）。

## 5. 重导入（关键，不做的活等于没改）

Godot 的 `--import` **在目录条目没变时不会重扫被改写的 PNG**。可靠姿势：

```powershell
# 往 props2 里放一个临时 png → --import → 删掉 → 再 --import
cmd /c "call ""$g"" --headless --path . --import > lab\_out_import.txt 2>&1"
```

改完必须用引擎内实测确认尺寸（`lab/_texsize.gd` 已经能打印 props2 的尺寸，必要时自己写一个探针），
并**实机截图**（窗口模式，`scripts` 里已有现成的 `lab/_school_shot.gd` 可以改）证明小学教室看起来不再是色块。

## 6. 交付物

- `assets/village/props2/*.png` 重画后的文件（**不要动** `assets/village/props/`）
- `lab/_mk_furn.py` 的改动（如果有）：保留旧函数、新增材质细节通道，注释写清每种材质的画法
- `docs/FEEDBACK-furn-art2.md`：改了哪几张、每张加了什么、四张实机截图路径、四条门禁的原始输出行
- 截图：`lab/_shots/furn2_school_desks.png`（教室全景）、`furn2_zoom_kezhuo.png`（课桌 6×）、`furn2_zoom_paodao.png`（跑道 6×）、`furn2_shen_bed.png`

## 7. 纪律

- 白名单：`assets/village/props2/**`、`lab/_mk_furn.py`、`lab/_*.py`（你自己的新脚本）、`docs/FEEDBACK-furn-art2.md`。
- **禁止**碰：`scripts/**`、`data/**`、`_ref/houses/**`、`assets/village/props/**`、`assets/village/scene/**`、`assets/npc/**`、`scenes/**`、`project.godot`、任何 `_mdtest/*.gd`。
- 提交纪律：一次一条 `git add <路径> && git commit -- <路径>`；禁止 `commit -a` / `amend` / `reset` / `rebase` / `stash`。
- **不许 push**。用户没发话就不推。
- 不要改 `props_extra.json` 的条目（只重画 png）。