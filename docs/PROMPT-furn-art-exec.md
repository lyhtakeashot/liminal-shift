# 任务书 · 家具贴图全覆盖（art-furn）

> 目标：**661 件家具全部有贴图**，把"色块草稿"清零。当前 261/661 有图，400 件（159 个不同名字）退成纯色矩形。

## 1. 现状（已实测，不要重新猜）

- 家具条目在 `_ref/houses/houses_data.json`，每栋一条 list，元素字段：`name`（中文名）/`rect`（`[x,y,w,h]`，单位**格**）/`clue`（bool）。
- 贴图解析链：`scripts/world_view.gd:924` → `AssetDraw.prop_draw(String(f["name"]), rect)` → `scripts/asset_draw.gd:prop_match(short, fw, fh)` → `props_by_short(short)` → manifest `_ref/art/_assets_a1a3/_a1a3_assets.json` 的 `props[]`（每项 `{id,name,short,w,h,px,layer,path}`），按 `|w-fw|+|h-fh|` 取最接近的一条。**取不到就画纯色矩形**（`world_view.gd:933-935`）。
- manifest 现有 **91 条 / 71 个 short**，全是 1926–1976 的农家物件（八仙桌、灶台、粮囤、条凳…），PNG 在 `assets/village/props/<short>_<w>x<h>.png`。
- 缺的 159 个名字集中在 2001/2026：`school` 154 件（课桌×48、讲台、黑板、课程表、图书角、书包架…）、`toyshop` 58（摇摇马、板车、四色垃圾桶…）、`market` 58（水泥袋堆、砂堆、脚手架…）、`shen_a4`/`shen_a5` 各 76（床头柜、梳妆台、电视柜、保险柜…）。
- 覆盖探针已经存在：`lab/_probe_furn.gd`（headless 跑，打印 `FURN_TOTAL/HIT/MISS/DISTINCT_MISS` 与缺失最多的 20 个）。**它就是你每轮的验收尺子。**

## 2. 做法（三层，按顺序）

### 第 1 层 · 别名复用（先做，收益最大）
建一张 `NAME_ALIAS`：`{家具名: 现有 short}`。凡是形状语义相同的，直接复用旧图，不改像素：
例如 `课桌→书桌`、`办公桌→书桌`、`书桌→书桌`、`八仙桌→八仙桌`、`条凳/长凳→条凳`、`衣柜/大衣柜/小衣柜→衣柜`、`单人床/大床/双人床→单人床|双人床`、`货架/书包架/图书角→书架`、`档案柜/文件柜/储物柜→柜`、`水缸/水池/洗手盆→水缸|洗手盆`、`柴火灶/土坯灶台→柴火灶`。
- 复用方式二选一，**优先 (a)**：(a) 在 manifest 里新增一条 `props[]`，`short` 写新名字、`path` 指向**已有的那张 PNG**（零像素工作）；(b) 复制 PNG 到新路径。
- 每加一条都要跑探针，记录 `MISS` 的下降数字。

### 第 2 层 · 参数化生成（主体工作量）
剩下真没近义件的（现代家什：黑板、讲台、课程表、电视柜、冰箱、饮水机、保险柜、洗衣机、四色垃圾桶、摇摇马、板车、脚手架、水泥袋堆、砂堆…），用 `lab/_mk_furn.py` **参数化生成**。

模板族（每个模板吃 `(w,h,palette,detail)`）：
`desk`（桌面+桌腿投影）、`counter`（台面+前立面）、`shelf`（层板横线+顶部受光）、`cabinet`（对开门缝+拉手）、`bin`（圆/方桶+盖）、`bed`（床面+被角）、`appliance`（方箱+面板+指示灯）、`pile`（堆料：水泥袋/砂/石料）、`toy`（摇摇马/板车，剪影优先）、`board`（黑板/公告板/课程表，正面矩形+边框）、`decal`（地面痕迹：地基痕迹、裂缝）。
画法硬规则（与现有 props 一致，**不可违反**）：
- 尺寸 = `w*32 × h*32`，**整数像素**，不放缩。
- 1px 深色描边；主体 **2~3 档平色**（受光/本色/背光），**禁止连续渐变、禁止抗锯齿**。
- 调色板从 `assets/village/props/*.png` 采样（暖木色 / 灰水泥 / 青灰金属 / 塑料亮色），**每张不超过 12 色**。
- 不要写文字（课程表/牌匾可以画成"几道横线"示意）。
- 文件名 `assets/village/props2/<name>_<w>x<h>.png`（**新目录，不许覆盖原作者文件**），manifest 条目写到 `_ref/art/_assets_extra/props_extra.json`，并让 `scripts/asset_draw.gd` 的 manifest 载入同时读这两份。

### 第 3 层 · 重点手挑（只做 8~12 张）
学校（`school`）与玩具店（`toyshop`）里玩家一定会走近看的：`黑板`、`讲台`、`课桌`、`书包架`、`摇摇马`、`板车`、`垃圾桶`（四色各一）、`收银台`。这几张生成后要**人工再修一轮**（手工画，别只跑脚本）。

## 3. 门禁（F1–F6，跑 `lab\_run.cmd lab\_out_furn.txt --path . -s res://lab/_probe_furn.gd`）

- **F1 `FURN_MISS=0`**（661 件全部命中贴图；`DISTINCT_MISS=0`）。
- **F2** 新增 PNG 全部 `w*32 × h*32`、RGBA、`opaque` 像素 > 30%、四角透明。
- **F3** 抽样 10 张：色数 ≤12、1px 描边存在、无渐变（相邻像素色差 ≤ 3 档中的一档）。
- **F4** 不许改 `data/frames.json`、`scripts/world_view.gd`、`houses_data.json` 的 `clue` 标记、`scripts/house_shape.gd` 的 `CLUE_TEXTS` 文案。
- **F5** 回归全绿：`asset_draw_check`、`scene_bake_check`（`checks` 与改前一致）、`interior_check`、`npc_check`、`sort_check`、`phasing_check`、`greybox_check`（`REACH_OK=true`，`solids/hotspots/standable/to_a5/blocked_at_step` **逐位不变**）。
- **F6** 四张实机截图（窗口模式 `lab\_shot.cmd`）：`school`（a5）、`toyshop`（a5）、`market`（a4）、`shen_a4` 主卧，各一张，证明不再是色块。

## 4. 白名单（只许改这些）

- 新建：`assets/village/props2/**`、`_ref/art/_assets_extra/props_extra.json`、`lab/_mk_furn.py`、`docs/FEEDBACK-furn-art.md`
- 可改：`scripts/asset_draw.gd`（只加"读第二份 manifest + 别名表"，不许动已有匹配逻辑的语义）
- 禁碰：`data/**`、`scripts/world_view.gd`、`scripts/house_shape.gd` 的 CLUE_TEXTS、`assets/village/props/**`（原作者文件）、`_mdtest/**`（除新建 `_mdtest/furn_check.gd` 若需要）
- **不 commit、不 push**：改完把文件留在工作区，由 lead 复验后提交。

## 5. 交付格式

`docs/FEEDBACK-furn-art.md`：①探针 `MISS` 三步下降数字（别名层 → 生成层 → 手挑层）；②新增条目数 / 复用条目数；③10 张抽样图路径；④四张实机截图路径；⑤没做到的名字清单（如果还有）与原因。