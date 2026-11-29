# FEEDBACK · 暗龛条件渲染（niche-hide）

**任务书**：`docs/PROMPT-niche-hide-exec.md`　　执行：`niche-hide`（子代理）　　时间：2026-11-29

**一句话**：磨坊 A2/A3 的「墙基暗龛」现在挂 `hidden_until: "mill::账桌"`，在账桌那条证据进
`EvidenceStore` 之前，它**不画、不可检视、不参与碰撞**；收集账桌之后自动出现，rect / 文案 /
其它家具一律未动。六套门禁全绿（fails=0）。

| 门禁 | 结果 | 备注 |
|---|---|---|
| `_mdtest/niche_hidden_check.gd` | **fails=0 / total=21** | N0a,N0b×2,N1,N2,N2b,N3×6,N4×4,N5a–d |
| `_mdtest/asset_draw_check.gd` | **fails=0** | 「A1–A3 家具命中 manifest 176 条」 |
| `_mdtest/furniture_solid_check.gd` | **fails=0** | 见 §4：`719` 那行基线由 lead 在 `38a4888` 改成两条断言 |
| `_mdtest/l10n_check.gd` | **fails=0** | L1a 英文模式 251 条、L4 切回 zh 213 条 |
| `_mdtest/greybox_check.gd` | **REACH_OK=true** | 基线逐位不变：9665 / 8177 / [145,155,793,395] |
| `_mdtest/scene_bake_check.gd` | **fails=0 / checks=3064** | |
| `lab/_enc_probe.py` | **bad=0** | files=148 |

---

## 1. 改动清单（4 个文件）

### 1.1 `scripts/house_shape.gd` —— 两处过滤（唯一的行为改动）

`const EvidenceStore = preload("res://scripts/evidence_store.gd")` 加在 :31（配 :27–30 的注释：
判据一律走数据字段，不写死家具名）。

`hotspots()` 循环体内，取到 `fd` 之后立刻判（:415–418）：

```gdscript
	for f in data.get("furniture", []):
		var fd: Dictionary = f
		# 条件渲染：hidden_until 指向的证物还没收集 → 这件家具此刻不存在（不可检视）。
		if fd.has("hidden_until") and not EvidenceStore.is_collected(String(fd["hidden_until"])):
			continue
		if not bool(fd.get("clue", false)):
			continue
```

`furniture_rects()` 同一位置（:503–506）：

```gdscript
	for f in data.get("furniture", []):
		var fd: Dictionary = f
		# 条件渲染：hidden_until 指向的证物还没收集 → 不画、也不参与碰撞（不挡路）。
		if fd.has("hidden_until") and not EvidenceStore.is_collected(String(fd["hidden_until"])):
			continue
		var r: Array = fd.get("rect", [0, 0, 1, 1])
```

两处都过滤的原因（任务书 §2.1）：只过滤 `hotspots` → 看不见但仍挡路；只过滤
`furniture_rects` → 看不见但仍能被 E 检视。

`CLUE_TEXTS` 里账桌的提示句各在原句末尾追加同一句（:75 mill_a2、:91 mill_a3）：

```
西墙那块砖比别处新一截，敲上去是空的。
```

（只加这一句，原句一字未改；加完的整串就是 §1.3 里 l10n 的键。）

### 1.2 `_ref/houses/houses_data.json` —— 只加一个键，两个暗龛各一处

两处都在对象**末尾**补 `"hidden_until": "mill::账桌"`（前面 `"zone": "house"` 那一行之后
插一行，`"yard_building": false` 补逗号），rect / name / short / note / clue / zone / 数组顺序
一律未动。键值不是手写的，是先算出来再落盘的（见 §3 的 `KEY` 两行）：

```
"note": "墙后(西) · 真《水簿》油布包 A3 出土",
"clue": true,
"zone": "house",
"yard_building": false,
"hidden_until": "mill::账桌"
```

### 1.3 `scripts/l10n_en.gd` —— 两条英文（键 = **追加后**的完整中文）

`scripts/l10n_en.gd:166-167`（mill_a2 账桌）与 `:182-183`（mill_a3 账桌），键就是**追加后**的整串原文：

```gdscript
	"同一本账簿，续了二十五年。字还是那么整齐。二月那页多出一行：未告陆家。三月那页夹着半张对折的纸，只剩上半截：……疑非陆万山……今夜去老井……西墙那块砖比别处新一截，敲上去是空的。":
		"The same ledger, continued for twenty-five years. The hand is still as neat. The February page has one line added: not told to the Lu family. The March page holds half a folded sheet, only the top half left: ...the hand is not Lu Wanshan's... went to the old well tonight... The brick in the west wall is a shade newer than the rest; knocked, it sounds hollow.",
	"同一本账簿还摊在桌上。纸发脆了，边角卷起来。最后几页空着，一个字也没有。西墙那块砖比别处新一截，敲上去是空的。":
		"The same ledger still lies open on the desk. The paper has gone brittle, the corners curled. The last pages are blank, not one character on them. The brick in the west wall is a shade newer than the rest; knocked, it sounds hollow.",
```

**这里和任务书 §3 的措辞冲突**：任务书写「键 = 加句前的完整中文原文」，但
`scripts/l10n.gd:75-78` 的 `l10n_t()` 是**整串精确查表**，用「加句前」的中文当键永远查不中，
运行时英文模式会回落到中文，`_mdtest/l10n_check.gd` 的 L1（逐条 CLUE_TEXTS 查 CJK）随即变红。
所以实际实现是：**新整串 → 新英文**，并**保留旧键**（旧英文没删，旧的整串若还有别处引用仍然翻得出来）。

### 1.4 `_mdtest/niche_hidden_check.gd`（新增）

`extends SceneTree`，`call_deferred("_run")`，跑完 `quit(0/1)`。除了任务书 §4 的 N1–N5，额外加了：

- **N0a**：两栋磨坊的「账桌」`furniture_key()` 必须相等（判据成立的前提，`scripts/evidence_store.gd:48-55`
  的 `HOUSE_FAMILY` 把 mill_a1/a2/a3 归一成 `mill`）；
- **N0b**：数据里的 `hidden_until` 必须**等于算出来的键**（防止手写抄错，也防止将来族名改动后静默失效）；
- **N2b**：见 §5 第 2 条 —— 任务书的 N2 断言本身是恒真的，补了一条真正会红的；
- **N5c/N5d**：改动前后给 `_mdtest/_evidence_test.json` 与 `res://.evidence_archive.json` 拍指纹
  （大小 + md5），保证测试没写盘。

---

## 2. 六套门禁原始输出

### 2.1 `niche_hidden_check` —— 全量原文

```
ERROR: Failed to open 'user://logs/godot2026-11-29T16.14.56.log'.
   at: copy (core/io/dir_access.cpp:429)
ERROR: Failed to open log file for writing: user://logs/godot.log
   at: rotate_file (core/io/logger.cpp:169)
Godot Engine v4.7.2.stable.steam.ed1daf0bf - https://godotengine.org

ERROR: Failed to read the root certificate store.
   at: get_system_ca_certificates (platform/windows/os_windows.cpp:2582)
AUDIO_READY streams=16 buses=Master,Ambient,SFX ambient= missing=
=== 暗龛条件渲染门禁 N1–N5 ===
KEY mill_a2 furniture_key(账桌) = mill::账桌
KEY mill_a3 furniture_key(账桌) = mill::账桌
PASS N0a 两栋磨坊的「账桌」归一到同一张卡（同族 mill）：mill::账桌
      ---- EvidenceStore 快照：cards=0 observations=0
      ---- 文件指纹（前）：{ "res://_mdtest/_evidence_test.json": "1430B md5=e8c238310956b43bdf02b490e3e76ba6", "res://.evidence_archive.json": "absent" }
PASS N0b mill_a2 的 hidden_until = mill::账桌（算出 mill::账桌）
PASS N0b mill_a3 的 hidden_until = mill::账桌（算出 mill::账桌）
      未收集 mill_a2：hotspots=3 furniture_rects=6
      未收集 mill_a3：hotspots=5 furniture_rects=19
PASS N1 未收集：mill_a2/mill_a3 的 hotspots 无「暗龛」（命中 0：[]）
PASS N2 未收集：furniture_rects 无 name=="墙基暗龛"（命中 0：[]）
PASS N2b 未收集：furniture_rects 按 short 名也没有「暗龛」（命中 0：[]）
PASS N3 前置：收集账桌后 is_collected=true（try_collect 返回 1）
PASS N3 mill_a2 收集后 hotspots 里「暗龛」出现 1 次（实际 1）
PASS N3 mill_a2 收集后 furniture_rects 里有「暗龛」
PASS N3 mill_a2 收集后 rect = [P: (32.0, 32.0), S: (32.0, 128.0)]（数据 [1, 1, 1, 4] → 期望 [P: (32.0, 32.0), S: (32.0, 128.0)]）
PASS N3 mill_a3 收集后 hotspots 里「暗龛」出现 1 次（实际 1）
PASS N3 mill_a3 收集后 furniture_rects 里有「暗龛」
PASS N3 mill_a3 收集后 rect = [P: (32.0, 32.0), S: (32.0, 128.0)]（数据 [1, 1, 1, 4] → 期望 [P: (32.0, 32.0), S: (32.0, 128.0)]）
PASS N4 mill_a2：furniture_rects 6 → 7（差 1）、hotspots 3 → 4（差 1）
PASS N4 mill_a2：其余 6 件家具（名 + rect）与未收集时逐条对上
PASS N4 mill_a3：furniture_rects 19 → 20（差 1）、hotspots 5 → 6（差 1）
PASS N4 mill_a3：其余 19 件家具（名 + rect）与未收集时逐条对上
PASS N5a EvidenceStore 已还原：cards 0→0、observations 0→0
PASS N5b 账桌卡状态与测试前一致（is_collected false → false）
PASS N5c res://_mdtest/_evidence_test.json 未被改动（1430B md5=e8c238310956b43bdf02b490e3e76ba6 → 1430B md5=e8c238310956b43bdf02b490e3e76ba6）
PASS N5d res://.evidence_archive.json 未被创建 / 未被改动（absent → absent）

NICHE_HIDDEN_DONE fails=0 total=21
```

（头部那两行 `user://logs` 报错是本沙箱 `%APPDATA%` 不可写的老现象，与本次改动无关；
`Failed to read the root certificate store` 同理。非零退出码只由 `fails` 决定。）

### 2.2 `asset_draw_check`

```
PASS A1–A3 家具命中 manifest 176 条
PASS 命中项的贴图画布尺寸符合 D6（不符 0 条）
ASSET_DRAW_CHECK_DONE fails=0
```

### 2.3 `furniture_solid_check`

```
[1b] REACH_MAP 复算：greybox 口径（只算墙）vs 家具感知口径
    家具感知口径: standable=9529 to_a5=7198 blocked_at_step=[165, 246, 1187, 733] band=234/240
  ---- standable 9665 → 9529（Δ=136，-1.4%）；to_a5 8177 → 7198（Δ=979，-12.0%）
  OK   全帧家具总数 719（45+52+81+195+346，数据里实际 719）
  OK   未揭晓的隐藏家具恰好 2 件（磨坊 A2/A3 墙基暗龛），实际 2 件；可见 717
FURN_SOLID_DONE fails=0
```

（前 3 行是该套自带的诊断打印，不是断言；`[1]` 段的「改前/改后」同理。）

### 2.4 `l10n_check`

```
L10N_CHECK cases=213
PASS L1a 英文模式：251 条文案无 CJK / 无空值
PASS L5a 八套回归都跑到了（缺 0 套）
PASS L5b 回归与基线一致（新红 0 条）
PASS L5c 几何基线 standable=9665 未变
PASS L5d 几何基线 to_a5=8177 未变
PASS L5e 几何基线 blocked_at_step=[145,155,793,395] 未变
L10N_CHECK_DONE fails=0
```

### 2.5 `greybox_check`

```
WALL_BLOCKED=true
TIME_FWD_REACHED=[1, 2, 3, 4] (期望 [1,2,3,4])
TIME_FWD_PHASING=false (期望 false：主路这个点五帧都可站，不该虚化)
TIME_FWD_FROM_A5=false (期望 false)
REACH_MAP={ "standable": 9665, "to_a5": 8177, "blocked_at_step": [145, 155, 793, 395], "band_total": 240, "band_full": 240, "band_ratio": "100%", "ratio": "85%" }
UNEXPLAINED_BLOCKS=0
REACH_OK=true (期望 true：卡点全部可解释)
```

### 2.6 `scene_bake_check`

```
SCENE_BAKE_CHECK_DONE fails=0 checks=3064
```

### 2.7 `python lab/_enc_probe.py`

```
ENC_PROBE files=148 bad=0
```

---

## 3. 收集前后的差（这是本次改动的核心事实）

```
未收集 mill_a2：hotspots=3 furniture_rects=6
未收集 mill_a3：hotspots=5 furniture_rects=19
（收集 mill::账桌 之后）
mill_a2：furniture_rects 6 → 7（差 1）、hotspots 3 → 4（差 1）
mill_a3：furniture_rects 19 → 20（差 1）、hotspots 5 → 6（差 1）
```

差**恰好各 1**，且其余家具「名 + rect」逐条对上（N4）—— 说明过滤没有误伤别的家具。

---

## 4. `furniture_solid_check` 的 `719` 基线（我改不动，lead 已改）

改前该行是写死的可见数断言：`_mdtest/furniture_solid_check.gd:542`
`_ok(all.size() == 719, "全帧家具总数 719（45+52+81+195+346，实际 %d）")`。
暗龛在 A2/A3 各藏 1 件后可见数必然是 717，这条是**唯一**红点（`fails=1`）。

该文件不在我的白名单里，我没有动；由 lead 在 `38a4888` 改成「数据层总数钉死 719 + 未揭晓隐藏
家具恰好 2 件」两条断言（现 `_mdtest/furniture_solid_check.gd:545-558`），现在 `fails=0`。
**我没有提交这个文件。**

---

## 5. 我以为对、但其实没验证到的地方（按风险排序）

1. **碰撞层的「帧缓存」会让收集后的暗龛继续挡路，直到换帧/重载（读码确认，未跑过）。**
   `scripts/timeline.gd:414` 的碰撞层也吃 `HouseShape.furniture_rects`，但按帧下标缓存进
   `_furn_layers`（声明 :55，读取 :398 `if _furn_layers.has(fi): return`，写入 :422），
   **只在 `load_frames()`（`scripts/timeline.gd:100` `_furn_layers.clear()`）里作废**。
   而收集这条路 `scripts/main.gd:528-536`（`try_collect` → `save()` → 播音效 → `archive.flash_collected`）
   **完全没有碰 timeline**，全仓 `load_frames()` 只有 `scripts/main.gd:71` 一处调用（启动/换帧）。
   ⇒ 在 A2 里当场捡到账桌：画面（`world_view.gd:545 _draw_front → _collect_front()`，
   家具实体在 :726 现取 `furniture_rects`）和 HUD 检视点**立刻**正常，但那 4 格**碰撞依旧**，
   直到跳帧或重开。
   这属于白名单外的文件，**只报不改**。修法：`main.gd:532` 之后加 `tl._furn_layers.clear()`（或发信号），
   一行，但由 lead 定，且得配一条「同帧收集后 furniture_free 立刻变空」的门禁。
   **这一条我没有端到端跑过**（headless 里没有「边走边捡」的驱动），是读码结论。

2. **任务书 §4 的 N2（`name=="墙基暗龛"`）是恒真断言。**
   `scripts/house_shape.gd:512` 写的是 `"name": String(fd.get("short", fd.get("name", "")))`，
   暗龛的 `short` 是「暗龛」（manifest 里 `qiangji_ankan_1x4` 的 `short` 也是「暗龛」），
   所以 `name` 永远不是「墙基暗龛」，N2 恒真。
   证据：改数据**之前**我跑过一次（16:13:03），当时 `hotspots` 里「暗龛」命中 2 次（暗龛明明还在），
   N2 却 PASS —— **但那份输出已经被后来的重跑覆盖掉了**（`lab/_out_niche.txt` 现在是终态那次），
   所以这条靠的是 :512 这行代码，不是我手上还有的日志。我保留 N2 原样（照任务书），
   另加 **N2b** 用 `short` 名「暗龛」做真正会红的检查。

3. **`l10n_en.gd` 的键与任务书措辞相反**（见 §1.3）。如果将来有人按任务书字面把键改回「加句前的
   中文」，英文模式会静默回落中文，`l10n_check` L1 会立刻报 CJK —— 这也是我加 L1a 顺带覆盖到的唯一
   一次验证机会，**真机英文模式的观感我没看过**。

4. **`lab/_l10n_l5.txt` 是旧文件，L5 的结论不是这一轮跑出来的。**
   `l10n_check` 的 L5a–L5e 读的是 `lab/_l10n_l5.txt`（mtime 2026-11-29 14:39:39，62821B），
   里面记的是**上一轮**八套回归的结果。也就是说：L5b/L5c/L5d/L5e 的「未变」是旧账，我只亲手跑了
   本次要求的六套；其余没跑过，无法保证没有被这次改动碰红。（greybox 的三个基线我自己复跑过，
   是逐位一致的 —— 见 §2.5。）

5. **`asset_draw_check` 的「命中 176 条」是能对上账的，但不是我亲手拍的「改前」数值。**
   断言本身是下限：`_mdtest/asset_draw_check.gd:198` `_ok(matched > 100, "A1–A3 家具命中 manifest %d 条" % matched)`，
   所以红绿本身说明不了暗龛有没有从命中里消失（177 / 176 / 170 都会绿）。
   我事后查了 manifest：`_ref/art/_assets_a1a3/_a1a3_assets.json` 里有一条
   `{"id":"qiangji_ankan_1x4","name":"墙基暗龛","short":"暗龛","w":1,"h":4,"houses":["mill_a2","mill_a3"],"path":"assets/village/props/qiangji_ankan_1x4.png"}`
   —— `short`+`1×4` 和数据里暗龛的 rect `[1,1,1,4]` 完全对齐 ⇒ 它**改前是能命中贴图的**。
   而 A1–A3 的家具原始数 = 45+52+81 = **178**（`furniture_solid_check` 打印的分帧数），
   现在命中 176 = 178 − 2 ⇒ 走掉的正是两栋磨坊各一件暗龛。
   **这是我拿 manifest + 分帧数反推的，不是「改前跑一遍拿到 178」**。

6. **`furniture_solid_check` 里 `standable 9665 → 9529 / to_a5 8177 → 7198` 这组诊断差值，我无法
   证明只受暗龛影响。** 它是「只算墙」vs「算墙+全部家具」的口径差（-979 的量级明显来自全部家具，
   不是那 4 格），而且这一套对这两个数字**没有断言、也没有基线文件**。它绿不代表我验证了什么。

7. **UI 观感没看。** headless 只验证了数据层（hotspots / furniture_rects）。暗龛消失后那块墙的
   「视觉缺口」是否突兀、账桌那句话在提示框里的换行是否难看、英文那句是否过长撑破提示框 ——
   **全都没验证**，需要在编辑器/真机里目视。

8. **「拿到账桌之前」的覆盖面：运行时侧我扫全了，历史脚本没有。**
   全仓 `scripts/` 里直接遍历 `data["furniture"]` 的**只有** `scripts/house_shape.gd:414`（hotspots）与
   `:502`（furniture_rects）；其它消费者都走这两条通道 —— `scripts/world_view.gd:726`（画）、
   `scripts/timeline.gd:414`（碰撞层）、`scripts/frame_data.gd:56`（把 hotspots 汇进 frames，
   HUD/检视吃的就是它），`scripts/main.gd:521` 只取 `furniture_key`、不碰家具数组。
   所以**运行时没有绕过这两处的读取口**。但 `_archive/lab-2026-11-26/_l4_coverage_check.gd:48`
   这类**历史脚本**是直接遍历 `hd.get("furniture")` 的（不在现役门禁里，没跑），
   将来若有人把它复活，会把藏起来的暗龛当「已存在」算进去。

---

## 6. 环境说明（为什么 `git status` 里会看到两个跟这次改动无关的文件）

我跑门禁期间（16:23:42–16:23:59）有**另一条并发的回归批**在同一个工作区里跑
（写出的是 `lab/_out_camera_check.txt` / `lab/_out_diary_check.txt` / `lab/_out_ending_*.txt` 这批，
不是我用的文件名）。它留下两样东西：

- `_mdtest/_evidence_test.json` 被改（账桌那条 observation 的 `text` 同步成了新的 clue 全文，
  因为 `_mdtest/evidence_archive_check.gd:216` 会 `EvidenceStore.save()`）；
- `res://.evidence_archive.json` 被创建（gitignore 第 61 行，不进版本库）。

这两样**不是我的提交物**，我也没有去还原它们（那是别人正在跑的中间产物）。
我的 `niche_hidden_check` 最后一次跑（16:24:21）是在它们已经存在的情况下做的，
指纹「前 / 后」一致 ⇒ 本套本身确实不写盘：

```
PASS N5c res://_mdtest/_evidence_test.json 未被改动（1592B md5=2efd7cbcd39a1d12521126bb44adf879 → 1592B md5=2efd7cbcd39a1d12521126bb44adf879）
PASS N5d res://.evidence_archive.json 未被创建 / 未被改动（2193B md5=4aa4dc51530af2c50eb20d9f5025a61d → ...）
NICHE_HIDDEN_DONE fails=0 total=21
```

（这份 `_out_niche_final.txt` 留在 `lab/` 里。更早那一次 16:14:56 的跑，两个文件都还是
`absent` / `1430B md5=e8c2…`，与 §2.1 贴的一致。）
