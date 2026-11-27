# 反馈：中文字体落地（b1-font / 2026-11-27）

任务书：`docs/PROMPT-font-exec.md`。结论：**F1–F5 全过，`FONT_CHECK_DONE fails=0`，九套回归全绿且 greybox 数字逐位不变。**
工程从此有字→ Web 导出不会整屏豆腐块（前提见 §4「已知代价」）。

---

## 1. 改了什么（4 个文件，全部在授权范围内）

| 文件 | 状态 | 大小 | 说明 |
|---|---|---|---|
| `assets/fonts/NotoSansSC-VF.ttf` | 新增 | 17,773,244 B（16.95 MiB） | 从 `C:\Windows\Fonts\` 拷入的 Google Noto Sans SC 可变字体，SIL OFL 1.1 |
| `assets/fonts/OFL.txt` | 新增 | 6,017 B | 来源 + 取证 + SHA-256 + 版权声明 + 逐字照录的 OFL 1.1 正文 |
| `assets/fonts/NotoSansSC-VF.ttf.import` | 新增 | 777 B | **必须一起提交**：Godot 不 `--import` 就 `load()` 不到字体（见 §5） |
| `project.godot` | 改 4 行 | — | 新建 `[gui]` 段，`theme/custom_font="res://assets/fonts/NotoSansSC-VF.ttf"` |
| `_mdtest/font_check.gd` | 新增 | 378 行 | F1–F3 断言 + 全项目用字扫描 + F5 截图/字形探针 |

字体 SHA-256（源与目标一致，复制无损）：
`763146584CF0710223441356B4395E279021B0806C196614377A7A0174AE074A`

`project.godot` 的 diff（就这一处）：

```diff
 [display]
 window/stretch/scale_mode=0
 
+[gui]
+
+theme/custom_font="res://assets/fonts/NotoSansSC-VF.ttf"
+
 [input]
```

`scripts/**`、`assets/npc/**` 一个字没碰。

---

## 2. F1–F3 实测（`_mdtest/font_check.gd`，headless）

```
FONT_BYTES=17773244 (16.95 MiB)
gui/theme/custom_font="res://assets/fonts/NotoSansSC-VF.ttf"
PASS F1 字体 >15MB / OFL.txt 含 "SIL Open Font License" / 记了 Reserved Font Name
PASS F2 theme/custom_font 指向该文件；ResourceLoader.exists() = true
get_supported_chars() 长度=30890   CJK 汉字码位数=27558
PASS F3 「中」「年」「村」「井」三路命中（chars.contains + 码位表 + has_char）
PASS F3 全角标点「· ，。：—（）…」与拉丁「A 0 %」都有字形
PROJECT_CJK_USED=1248  MISSING=0
FONT_CHECK_DONE fails=0
```

- **F3 不只是查那四个字**：另外把 `res://scripts`、`res://data`、`res://scenes` 里 `.gd/.json/.tscn/.txt/.md` 全部扫了一遍，收集项目实际用到的汉字 **1248 个**，逐字核对 `get_supported_chars()`，**漏字 0**。这条才是「Web 上不会出现零星豆腐块」的真保险。
- 度量（供排版估）：`height(20)=24.0 ascent=20.0 descent=4.0`；`"空间轴 · SPACE"@20 = 146.0 × 24.0`；`"中"@20 = 20.0`（全角宽度正确，不会挤成一坨或撑破）。
- `THEMEDB_FALLBACK name=Noto Sans SC path=res://assets/fonts/NotoSansSC-VF.ttf same_file=true` —— 这个设置就是 `ThemeDB.fallback_font`，而 `scripts/hud.gd:19 var font: Font = ThemeDB.fallback_font` 直接吃它，所以 **HUD 一行代码都不用改**。

---

## 3. 三个要 lead 拍板的发现

### ① 这个 VF 文件的默认实例是 **Thin（wght=100）**，全 UI 瞬间变细

```
FONT_NAME=Noto Sans SC   STYLE=Thin   WEIGHT=100
VARIATIONS={ 2003265652: (100, 900, 100) }
```

Noto CJK 的 VF 有 7 个命名实例（100/300/350/400/500/700/900），Windows 这份 `NotoSansSC-VF.ttf` 的**默认坐标是 100**，直接挂 `.ttf` 就等于全游戏用 Thin。

20px（HUD 实际字号）同一句话的墨量实测（`_mdtest/font_shots/weight_cmp.png`）：

| wght | 100（当前生效） | 400 | 500 |
|---|---|---|---|
| 20px 一行墨量 | **1124** | 1986 | 2541 |

改前（系统兜底字体）是常规字重，改后明显变细：顶栏「空间轴 · SPACE」发虚，底部操作提示（`alpha 0.45` 的白字压在草地/时间轴带上）**在明亮背景上可读性下降**。

**没有擅自改**（任务书要求 `theme/custom_font` 指向那个 `.ttf`，且字重是全局观感决策）。若采纳 400，改法如下（一句都不动 `scripts/`）：

```
# 新建 assets/fonts/NotoSansSC-400.tres
[gd_resource type="FontVariation" load_steps=2 format=3]

[ext_resource type="FontFile" path="res://assets/fonts/NotoSansSC-VF.ttf" id="1_font"]

[resource]
base_font = ExtResource("1_font")
variation_opentype = {
2003265652: 400
}
```

```
# project.godot
theme/custom_font="res://assets/fonts/NotoSansSC-400.tres"
```

（`2003265652` 就是 `"wght"` 标签按大端读成的 int；字重变化**不改字宽**，全角中文仍是 20px，排版不会位移。）改完请重跑 F4/F5。**要我改就说一声，五分钟的事。**

### ② `allow_system_fallback` 默认开 —— 本地看着正常 ≠ Web 正常

`FontFile.allow_system_fallback` 默认 `true`：字体缺字形时 Godot 会去系统字体池里捞一个来补。所以**在 Windows 上，哪怕字体只有拉丁，中文也会被系统字体顶上去，肉眼看不出豆腐块**——一到 Web（没有系统字体池）就整屏方格。

`font_check.gd` 的字形探针因此**关掉兜底**再验（`strict.allow_system_fallback = false`），并放了一个「缺字形对照」：私用区码位 `U+E123`（字体自报 `has_char=false`）在 Godot 里被画成**方框里写 E123 的占位符**；真字格与它结构完全不同：

```
INK 逐格墨量（中/年/村/井）=[917, 1014, 1058, 973]
INK 缺字形占位符（U+E123）=墨量 3096
SIG 真字两两最小差=54 格；真字与占位符最小差=85 格（共 144 格）
```

判据不是「有墨就算过」（方框也有墨），而是 12×12 粗网格的字形指纹：四个字两两至少差 54 格、与占位符至少差 85 格（阈值 10 / 15）。**这才是「真的含中文字形」的像素级证据**，不是肉眼看一眼说「挺清楚」。

### ③ 任务书里关于 RFN 的那句是错的

`NotoSansSC-VF.ttf` 的 name 表写的是：

```
Copyright (c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.
```

即 **RFN = 'Source'，不是「无」**（Noto CJK 由 Adobe 贡献，沿用了 Source Han 的保留字名）。`OFL.txt` 已按实际写。这不影响现在：本项目**原样分发、未修改**，不触发 OFL 第 3 条；但**将来若子集化或改字形，必须去掉/替换 RFN 并改名**（否则违反许可）。已在 `OFL.txt` 正文里写明这条。

---

## 4. 已知代价（写进交付说明）

1. **包体 +16.95 MiB，没有 subset。** Web 首屏要多下一个 17 MB 的字体。若要压：用 `fonttools varLib.instancer` 定到 wght=400 再 `pyftsubset` 到项目实际用字（1248 字），大约能到 300–600 KB；代价是**必须改名**（见 ③）并重跑 `font_check.gd` 的全量用字扫描（1248 字 MISSING 必须还是 0）。
2. **不 subset 的好处**：将来剧情加新字不会突然掉字形；现在 1248 字全覆盖是「现在」的快照，字体本体覆盖 27558 个汉字。
3. 字体经过 `--import` 生成 `.import` 才能 `load()`；`.import` 必须随字体一起提交，否则干净 clone 上会报
   `No loader found for resource: res://assets/fonts/NotoSansSC-VF.ttf` + `Error loading custom project font ... at initialize_theme (scene/theme/theme_db.cpp:84)`。

---

## 5. F4 回归（全部 exit=0，与基线逐位比对）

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
| `hud_layout_check`（额外） | `fails=0` | 一致 —— **换字体没有把 HUD 排版撑坏** |

`assets/npc/**` 与 `scripts/**` 零改动，所以其它子代理的线不受影响。

复现（每套都用这个姿势，别用 `Start-Process` / `&`）：

```
cmd /c '"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path . -s res://_mdtest/font_check.gd > lab\_out_font.txt 2>&1'
```

---

## 6. F5 实机截图（去 `--headless`，会开窗口）

生成命令（产物落在 `_mdtest/font_shots/`，跑一次就全出来）：

```
cmd /c '"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path . -s res://_mdtest/font_check.gd -- --shots > lab\_out_font_shots.txt 2>&1'
```

| 截图 | 内容 |
|---|---|
| `_mdtest/font_shots/hud_inspect_a1.png` | A1 检视卡「石井」标题 + 折行正文（64 字，含「绳索/村/井/1926 年」）+ 顶栏 |
| `_mdtest/font_shots/hud_inspect_a5.png` | A5 检视卡「老街相册」（2026 年文本），确认换帧后中文仍在 |
| `_mdtest/font_shots/hud_hint_a1.png` | 收起检视卡后的底部操作提示「WASD 走 SHIFT 进时间轴 E 检视」（能看出 Thin 偏淡） |
| `_mdtest/font_shots/glyph_probe.png` | 96px 黑底白字「中年村井」+ 缺字形占位符对照（方框 E123） |
| `_mdtest/font_shots/weight_cmp.png` | 20px 同句 wght=100/400/500 对比 |

**截图没进 commit**（任务书只给 `project.godot` / `assets/fonts/**` / `_mdtest/font_check.gd` / 本文件四个位置，`_mdtest/font_shots/` 不在其中）。它们在**工作区**里，且一条命令可复现。要入库我另加一次 commit。

---

## 7. HUD 布局：没有挤压/溢出，但有两点观感要记

结论：`hud_layout_check fails=0`，顶栏 36px 装得下 20px 字，检视卡折行按实测宽度重算，**没有一处溢出或重叠**。另外三点给人眼存档：

1. **顶栏居中项**：`hud.gd:156` 本来就用 `font.get_string_size()` 实测宽度居中（不是写死偏移），所以「空间轴 · SPACE」从 137px 变成 146px 也不会偏出；这条设计当初就为换字号留过口子。
2. **底部提示偏淡**：`hud.gd:243` 空间轴模式下 `a=0.45`，Thin 笔画又细，压在亮草地上很吃力（见 `hud_hint_a1.png`）。采纳 §3① 的 wght=400 会明显好转；若 lead 想只调这一处，改 `0.45 → 0.62` 左右即可（**但那是 hud.gd，不在我的授权内，我没动**）。
3. **带检视卡时没有底部提示是既有设计**：`hud.gd:239 if hotspot_visible: return`，别误判成「字体把字吃掉了」。

---

## 8. 提交

只 `git add` 这四处（`project.godot`、`assets/fonts/`、`_mdtest/font_check.gd`、本文件），本地 commit 一次，**没 push**，没 `git add -A`（工作区里还有别的子代理的改动）。
