# 反馈：中文字体落地（b1-font / 2026-11-27，含 lead 验收后改字重 + 关兜底）

任务书：`docs/PROMPT-font-exec.md`。**F1–F5 全过，`FONT_CHECK_DONE fails=0`，九套回归全绿且 greybox 数字逐位不变。**
工程从此有字 → Web 导出不会整屏豆腐块（前提与代价见 §4）。

**2026-11-27 第二轮（lead 验收后）**：
1. 全局字体改成 `FontVariation(wght=400)`（VF 默认实例是 Thin，HUD 发虚）——已改，见 §3① 的「400 前后」对照。
2. 关掉系统字体兜底——已生效，但**不能做在 `.tres` 上**（`FontVariation` 没有这个属性），做在 `.import` 的导入参数里，见 §3②。

---

## 1. 改了什么

| 文件 | 状态 | 大小 | 说明 |
|---|---|---|---|
| `assets/fonts/NotoSansSC-VF.ttf` | 新增 | 17,773,244 B（16.95 MiB） | Google Noto Sans SC 可变字体，SIL OFL 1.1 |
| `assets/fonts/OFL.txt` | 新增 | 6,017 B | 来源 + 取证 + SHA-256 + 版权声明 + 逐字照录的 OFL 1.1 正文 |
| `assets/fonts/NotoSansSC-VF.ttf.import` | 新增后改 | 36 行 | **必须随字体提交**；第二轮把 `allow_system_fallback=true` 改成 `false` |
| `assets/fonts/NotoSansSC-400.tres` | 新增 | 10 行 | `FontVariation`：`base_font` = 那个 ttf，`variation_opentype = {2003265652: 400.0}` |
| `project.godot` | 改 1 行 + 4 行 | — | 新建 `[gui]` 段，`theme/custom_font` 指向 `NotoSansSC-400.tres` |
| `_mdtest/font_check.gd` | 新增后改 | 约 400 行 | F1–F3 断言 + 全项目用字扫描 + F5 截图/字形探针 + F2 的「400 / 关兜底」断言 |

字体 SHA-256（源与拷贝一致）：`763146584CF0710223441356B4395E279021B0806C196614377A7A0174AE074A`

`assets/fonts/NotoSansSC-400.tres`（Godot `ResourceSaver` 自己序列化的，不是我手抄的语法）：

```ini
[gd_resource type="FontVariation" format=3]

[ext_resource type="FontFile" path="res://assets/fonts/NotoSansSC-VF.ttf" id="1_pexf6"]

[resource]
base_font = ExtResource("1_pexf6")
variation_opentype = {
2003265652: 400.0
}
```

`project.godot`：

```diff
 [display]
 window/stretch/scale_mode=0
 
+[gui]
+
+theme/custom_font="res://assets/fonts/NotoSansSC-400.tres"
+
 [input]
```

`scripts/**`、`assets/npc/**` 一个字没碰；ttf 本体与 `.import` 都在（没删没改名）。

---

## 2. F1–F3 实测（`_mdtest/font_check.gd`，headless，第二轮后）

```
FONT_BYTES=17773244 (16.95 MiB)
PASS F1 字体 >15MB / OFL.txt 含 "SIL Open Font License" / 1.1 版 / 记了 Reserved Font Name
gui/theme/custom_font="res://assets/fonts/NotoSansSC-400.tres"
PASS F2 custom_font 指向 .tres；ResourceLoader.exists() = true
PASS F2 .tres 是 FontVariation；base_font 指向 NotoSansSC-VF.ttf
PASS F2 字重 wght=400（实测 400.0）
PASS F2 底层 FontFile 已关系统兜底（allow_system_fallback=false）
get_supported_chars() 长度=30890   CJK 汉字码位数=27558
PASS F3 「中」「年」「村」「井」三路命中（chars.contains + 码位表 + has_char）
PASS F3 全角标点「· ，。：—（）…」与拉丁「A 0 %」都有字形
PROJECT_CJK_USED=1248  MISSING=0
THEMEDB_FALLBACK name=Noto Sans SC path=res://assets/fonts/NotoSansSC-400.tres
                 is_variation=true wght=400.0 allow_system_fallback=false
PASS F2 ThemeDB.fallback_font 就是那个 .tres（HUD 的 font 变量吃它）
FONT_CHECK_DONE fails=0
```

`hud.gd:19 var font: Font = ThemeDB.fallback_font` 直接吃 `ThemeDB.fallback_font`，所以换字体**HUD 一行代码都不改**；最后那条断言就是在验「引擎真正在用的那个字体对象」确实是 400 + 无兜底，而不只是「设置字符串写对了」。

- F3 不只查那四个字：把 `res://scripts`、`res://data`、`res://scenes` 里 `.gd/.json/.tscn/.txt/.md` 全扫一遍，收集项目实际用到的汉字 **1248 个**，逐字核对，**漏字 0**。这条才是「Web 上不会蹦零星豆腐块」的真保险。
- 度量：`height(20)=24.0 ascent=20.0 descent=4.0`（**行高不变**，换字重不影响行距）；`"中"@20=20.0`（全角不胖不瘦）；`"空间轴 · SPACE"@20` 从 Thin 的 **146.0 → 400 的 149.0**（+2%，见 §3①）。

---

## 3. 两个要拍板的点（第①条已按指示执行，第②条有技术订正）

### ① 字重：已从默认 Thin 改成 **400**，前后对照如下

这个 VF 文件的默认坐标就是 100：

```
FONT_NAME=Noto Sans SC   STYLE=Thin   WEIGHT=100
VARIATIONS={ 2003265652: (100, 900, 100) }
```

**同一句话、同一位置的墨量（20px，黑底白字，`weight_cmp.png` 一帧拍三档）：**

| wght | 100（旧） | 400（现） | 500 |
|---|---|---|---|
| 20px 一行墨量 | 1124 | **1986（+77%）** | 2541 |

**真实场景截图里「够亮的像素」数（前后两张图走同一条代码路径，只差字体）：**

| 区域 | Thin(100) | 400 | 亮多少 |
|---|---|---|---|
| 顶栏文字（`luma>150`，0..36 行） | 223 | 894 | 4.0× |
| 底部操作提示（`luma>120`，688..720 行） | 762 | 1349 | 1.8× |
| 检视卡正文（`luma>190`，面板内 1180×120） | 138 | 2845 | 20.6× |

最后一行最能说明问题：**Thin 时 44 个字的正文几乎没有像素能到全亮**（灰蒙蒙），到 400 才「实」。肉眼对照也一致：Thin 下世界里的热点小标签（「茅房」「水井」「柴堆」）基本看不见，400 下能读。

**一个订正**：我上一版反馈说「字重不改字宽」是**错的**。实测 `"空间轴 · SPACE"@20` 由 146.0 变成 149.0（+2%），`"中"@20` 仍是 20.0（全角不变）、`height(20)` 仍是 24.0（行高不变）。所以只有拉丁/空格变宽一点点，中文格不变——检视卡正文仍是一行（67 字 ≈ 1160px < 折行阈值 1184），没有因为换字重而多折一行。

要不要再往上推 500，就看你判：500 的墨量是 2541（再 +28%），但笔画开始发闷、像素风会显得糊。我的意见是**400 到这就够**，`_mdtest/font_shots/weight_cmp.png` 里三档并排，你看一眼就能定。

### ② 系统兜底：已关，但**不在 `.tres` 上**——`FontVariation` 根本没有这个属性

`allow_system_fallback` 是 **`FontFile`** 的属性，`FontVariation` 继承的是 `Font`。用 `ClassDB` 实测确认（Godot 4.7.2）：

```
Font          props=["fallbacks"]
FontFile      props=["data","generate_mipmaps","disable_embedded_bitmaps","antialiasing",
                     "font_name","style_name","font_style","font_weight","font_stretch",
                     "subpixel_positioning","keep_rounding_remainders",
                     "multichannel_signed_distance_field","msdf_pixel_range","msdf_size",
                     "allow_system_fallback","force_autohinter","modulate_color_glyphs",
                     "hinting","fixed_size","fixed_size_scale_mode",
                     "opentype_feature_overrides","oversampling"]
FontVariation props=["base_font","Variation","variation_opentype","variation_face_index",
                     "variation_embolden","variation_transform","OpenType Features",
                     "opentype_features","Extra Spacing","spacing_glyph","spacing_space",
                     "spacing_top","spacing_bottom","Baseline","baseline_offset",
                     "Palette","palette_index","palette_custom_colors"]
```

所以在**导入参数**上关（等同于编辑器 Import 面板里那个 "Allow System Fallback" 勾选框），改的是 `assets/fonts/NotoSansSC-VF.ttf.import` 第 22 行：

```diff
-allow_system_fallback=true
+allow_system_fallback=false
```

改完 `godot --headless --path . --import` 重导入，实测生效：

```
BASE path=res://assets/fonts/NotoSansSC-VF.ttf allow_system_fallback=false weight=100
THEMEDB_FALLBACK path=res://assets/fonts/NotoSansSC-400.tres is_variation=true
                 wght=400.0 allow_system_fallback=false
```

为什么这条重要（也是我坚持要验引擎实际对象的原因）：`allow_system_fallback` 开着时，缺字形会被**系统字体池**顶上去，Windows 上永远看不见豆腐块，一到 Web（没有系统字体池）整屏方格。关掉后，**本地就能看见**——字体没覆盖的字会画成「方框 + 码位」（我的探针里 `U+E123` 就是这个样子，墨量 3096、12×12 字形指纹与真字差 85/144 格）。现在 1248 个实际用字 `MISSING=0`，所以关掉不产生新缺字；将来剧情加新字若超纲，本地就会立刻报警，不用等上传 itch。

**已知副作用**：正因为兜底关了，**Windows 上引用任何字体没覆盖的字符都会显示方框**（以前会被系统字体偷偷补上）。这是我们要的「提前暴露」，但要是哪天美术/策划塞了 emoji 或生僻字，HUD 会直接方框——`font_check.gd` 的 1248 字扫描就是防这个的，改文案后跑一次即可。

### ③ RFN 更正（已按字体 name 表写进 `OFL.txt`）

```
Copyright (c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.
```

即 **RFN = 'Source'**，不是「无」（Noto CJK 由 Adobe 贡献，沿用 Source Han 的保留字名）。现在原样分发不触发 OFL §3；将来子集化/改字形必须改名。任务书那句「Reserved Font Name: 无」是笔误，lead 已确认。

---

## 4. 已知代价

1. **包体 +16.95 MiB，没有 subset。** Web 首屏要多下 17 MB。要压：`fonttools varLib.instancer` 定到 wght=400 再 `pyftsubset` 到 1248 字（约 300–600 KB），代价是**必须改名**（见 §3③）并重跑 `font_check.gd` 的全量用字扫描（MISSING 必须还是 0）。
2. **不做 subset 的好处**：将来加新字不会突然掉字形——字体本体覆盖 27558 个汉字，现在只用到 1248。
3. `.import` 必须随字体一起提交，且**改导入参数后要重跑 `--import`**；干净 clone 上少了 `.import` 会报
   `No loader found for resource: res://assets/fonts/NotoSansSC-VF.ttf` + `Error loading custom project font ... at initialize_theme (scene/theme/theme_db.cpp:84)`。

---

## 5. F4 回归（第二轮改字重后**全部重跑**，全部 exit=0）

| 套件 | 结果 | 与基线 |
|---|---|---|
| `greybox_check` | `solids=238/299/379/649/834`、`standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`band 288/288 100%`、`ratio 90%`、`UNEXPLAINED_BLOCKS=0`、`REACH_OK=true` | **逐位一致** |
| `scene_bake_check` | `fails=0 checks=3048` | 一致 |
| `phasing_check` | `fails=0 warns=0` | 一致 |
| `npc_check` | `fails=0` | 一致 |
| `sort_check` | `fails=0` | 一致 |
| `asset_draw_check` | `fails=0` | 一致 |
| `hearsay_check` | `fails=0 warns=0` | 一致 |
| `camera_band_check` | `checks=32 FAILS=0` | 一致 |
| `interior_check` | `RESULT: ALL PASS`（`WALLS=62 INTERIOR_CELLS=43`） | 一致 |
| `hud_layout_check`（额外） | `fails=0` | 一致 —— **改字重没有把 HUD 排版撑坏** |

`assets/npc/**`、`scripts/**` 零改动，不影响其它子代理的线。

复现（每套都用这个姿势，别用 `Start-Process` / `&`）：

```
cmd /c '"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path . -s res://_mdtest/font_check.gd > lab\_out_font.txt 2>&1'
```

---

## 6. F5 实机截图（**第二轮已全部重截**）

```
cmd /c '"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path . -s res://_mdtest/font_check.gd -- --shots > lab\_out_font_shots.txt 2>&1'
```

| 截图（现在的 400） | 同名 Thin 存档 | 内容 |
|---|---|---|
| `_mdtest/font_shots/hud_hint_a1.png` | `before_thin/hud_hint_a1.png` | **底部操作提示**「WASD 走 SHIFT 进时间轴 E 检视」（我最关心的那条淡字） |
| `_mdtest/font_shots/hud_inspect_a1.png` | `before_thin/hud_inspect_a1.png` | **检视卡正文**「石井」+ 67 字折行正文 + 顶栏 |
| `_mdtest/font_shots/hud_inspect_a5.png` | `before_thin/hud_inspect_a5.png` | A5「老街相册」，换帧后中文仍在 |
| `_mdtest/font_shots/glyph_probe.png` | `before_thin/glyph_probe.png` | 96px「中年村井」+ 缺字形占位符对照 |
| `_mdtest/font_shots/weight_cmp.png` | `before_thin/weight_cmp.png` | 20px 同句 wght=100/400/500 三档并排 |

`_mdtest/font_shots/before_thin/` 是改字重前的 Thin 原图，**同一条命令同机位**，可以直接叠对比（A/B 都在这一个目录层级下）。截图没进 commit（不在任务书授权的四个路径里），一条命令即可复现。

---

## 7. HUD 布局：没有挤压/溢出

`hud_layout_check fails=0`，顶栏 36px 装得下 20px 字，检视卡按实测宽度折行，**没有一处溢出或重叠**。三点记录：

1. **顶栏居中项**：`hud.gd:156` 本来就用 `font.get_string_size()` 实测宽度居中（不是写死偏移）——所以「空间轴 · SPACE」146→149px 也不会偏出。这条设计当初就为换字号/字重留过口子。
2. **底部提示**：`hud.gd:243` 空间轴模式下 `a=0.45`，Thin 时确实糊（亮像素 762），400 后是 1349、够读。若还想更清楚，可把 `0.45` 抬到 `0.55~0.62`（**`hud.gd` 不在我的授权内，我没动**）。
3. **带检视卡时没有底部提示是既有设计**：`hud.gd:239 if hotspot_visible: return`，别误判成字体把字吃掉了。

---

## 8. 提交

第一轮 `75eed34`；第二轮（400 + 关兜底）另一次 commit。只 `add` 我碰的那几个文件（`project.godot`、`assets/fonts/`、`_mdtest/font_check.gd`、本文件），**没 push**，没 `git add -A`。