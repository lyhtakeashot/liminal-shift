# 门/墙/碰撞语义重做（用户 2026-11-29 18:00 定案）

## 0. 一句话

**画面上画出来的才有碰撞体积；画面上没有的一律不做碰撞。** 角色碰撞箱从 28×28 缩到 22×22，让 1 格门真能走过去。所有"豁免/白名单"手段全部删除。

## 1. 背景（为什么重做）

上一轮修「陆家进不去」时，我（lead）在 `scripts/timeline.gd` 加了 `DOOR_SLACK := 8.0`，把 1 格门向外各放 8px 当成「走廊白名单」放行，还给 `demolished` 拆墙残垣开了豁免。用户否决：

> 我一直说最小单位是32px，你调整它干嘛，我说进不去你不能挪东西吗？陆家进不去，但是显示是进得去的，你不应该把墙和实体的关系落实吗
> 改碰撞箱体积吧，关于a3的残垣，要按照墙的实际位置即玩家画面上的实际尺寸做，但凡画面上没有的，都别做碰撞体积

已核对的现状：

- `scripts/frame_data.gd:14` `const CHAR_RADIUS := 14.0` → 身体 28×28；门洞 1 格 = 32px ⇒ 左右各剩 2px，实际就是"看得见门、走不进去"。
  - 历史：`444faa2`（初始化）是 `7.0`，`1e3f882`（2026-11-21「TILE 16→32 全链升级」）随单位翻倍成 `14.0`。**不是这次改坏的，是一直偏胖。**
- `scripts/house_shape.gd:235 solid_rects()` 把 grid 里所有 `'#'` 都出矩形，**包括 `demolished` 格**；`:331-336` 又把这些格按"半高"渲染 ⇒ **画面上是一截矮墙，但碰撞是整格**，与用户要求相反。
- `scripts/timeline.gd` 里三套缓存：`_door_zones`（`:59`）、`_door_near`（`:65`）、拆墙豁口（`:67`），常量 `DOOR_SLACK := 8.0`（`:228`），取用点 `in_door_near()`（`:247`）、门洞走廊（`:256`）、`:354`。

## 2. 要做的事（按顺序）

### 2.1 角色碰撞箱 28 → 22

`scripts/frame_data.gd:14`：`const CHAR_RADIUS := 14.0` → `const CHAR_RADIUS := 11.0`，注释写明「身体 22×22，1 格门左右各留 5px；贴图 32×64 不变，碰撞只算脚下」。

**不要动 `scripts/player.gd` 的 `RADIUS`**——那是绘制用的脚底锚点，改了精灵会漂。

### 2.2 拆墙格 gogogo：不画 + 不挡

`scripts/house_shape.gd`：

1. 新增单一真源：
```gdscript
static func is_demolished(data: Dictionary, cell: Vector2i) -> bool:
	var out := false
	for d in data.get("demolished", []):
		var da: Array = d
		if int(da[0]) == cell.x and int(da[1]) == cell.y:
			out = true
			break
	return out
```
（若 `demolished` 在 `grid_of()` 里已经被用到，注意坐标系是**绝对格坐标**，见 `:293` 的告警。）

2. `solid_rects()`（`:235`）：`if row[i] == "#":` 之后追加 `if is_demolished(data, Vector2i(x0 + i, y0 + j)): continue`。

3. `_classify_walls()`（`:331-336`）：**删掉「第三步 demolished → 半高」**，改成被 `is_demolished()` 命中的格**直接不产出 render cell**（`continue`）。理由：拆掉的墙既没有像素，也不该有碰撞——"画面上没有的，都别做碰撞体积"。

⚠️ 注意：`WALL_CLASS_HALF` 是**南墙/东墙的正常渲染高度**（`:252-259` 注释），**不是**拆墙标记，绝对不要动那套分类逻辑。

### 2.3 删掉 DOOR_SLACK 全套

`scripts/timeline.gd`：

- 删 `const DOOR_SLACK := 8.0`（`:228`）与它上面那段解释性注释（`:224-227`）。
- 删 `_door_zones` / `_door_near` 缓存（`:59`、`:65`）与 `:101-102` 的 clear 调用。
- 删 `_door_zones_of()`（`:284`）、`_door_near_of()`（`:311`）、拆墙豁口函数与其缓存（`:317` 起、`:335`、`:354`），以及 `in_door_near()`（`:247`）与门洞走廊判定（`:256`）的调用点。
- `solid_free()` 恢复成朴素判定：`current().is_free(at) and furniture_free(at)`。
- **不要**顺手改 `move_phased` / `move_phasing` / `_nearest_free` 的算法，只把它们的过滤条件恢复成朴素版。

### 2.4 新门禁 `_mdtest/door_walk_check.gd`

打印格式：`DOOR_WALK_DONE fails=N checks=M`，每项 `PASS/FAIL <id> <说明>`。

- **D1 画面=碰撞**：对全部 5 帧 × 全部房屋，断言 `solid_rects()` 的格集合与 `wall_render_cells()` 的格集合**逐格相等**（对称差必须为 0）。这条是根本约束，任何将来的"豁免"都会让它立刻红。
- **D2 能进屋**：每栋每帧，从屋外 3 格处开始，只用单轴 `move_phased`（正向朝屋里）推进最多 400 步，必须进入 interior 格。
- **D3 拆墙格**：`demolished` 里的格，不得出现在 `solid_rects()`，也不得出现在 `wall_render_cells()`。
- **D4 1 格门可走**：每个 `'D'`/`'G'` 格，沿门中心线逐像素（1px 步进）用 `is_free()` 扫，必须连续无阻；且门中心左右各 ±5px 也必须可站（证明 22 宽身体有富余）。
- **D5 家具不挡门**：每个门格与其相邻一格内，`furniture_free()` 在门中心线必须为 true（若为 false，说明数据里有家具压门 ⇒ **报出来，不许改数据**）。

### 2.5 让旧门禁跟上

- `_mdtest/furniture_solid_check.gd:30` `const R := 14.0` → 改读 `FrameData.CHAR_RADIUS`；`:339` 的硬编码 `9665 / 8177 / [145,155,793,395]` 改成打印实测值并对比 `lab/_greybox_baseline.txt`（若不存在就读当前值并写出），**不许放宽、也不许删断言**。
- `_mdtest/camera_band_check.gd:27` `const RADIUS := 14.0` → 读 `FrameData.CHAR_RADIUS`。
- `_mdtest/l10n_check.gd:504-505` 断言的 `standable:9665` / `to_a5:8177` 会因碰撞箱变化而变 ⇒ 改成从 `lab/_greybox_baseline.txt` 读，不再写死。
- `lab/_door_probe.gd:22` `const R := 14.0` → 读 `FrameData.CHAR_RADIUS`。

## 3. 验收（交付时必须附上）

1. `DOOR_WALK_DONE fails=0`，四项数字都贴出来（房屋数 × 帧数、门数）。
2. 35 套旧检查全绿；`greybox` 新基线原样贴出：`standable / to_a5 / blocked_at_step / band_total`。
3. `git show --numstat` 只含 §4 白名单。
4. 一段实机截图：a3 陆家从院门走进去、a3 磨坊账房从拆墙那一排走进去（`lab/_shots/`）。
5. 反馈写进 `docs/FEEDBACK-door-semantics.md`：改了什么、新基线、哪些旧断言被迫更新、还有哪些旧门禁其实是假门禁。

## 4. 白名单 / 禁区

**可改**：`scripts/frame_data.gd`、`scripts/house_shape.gd`、`scripts/timeline.gd`、`_mdtest/door_walk_check.gd`（新建）、`_mdtest/furniture_solid_check.gd`、`_mdtest/camera_band_check.gd`、`_mdtest/l10n_check.gd`、`lab/_door_probe.gd`、`lab/_greybox_baseline.txt`（新建）、`docs/FEEDBACK-door-semantics.md`（新建）。

**禁区**：`data/frames.json`、`data/npc.json`、`_ref/houses/houses_data.json`（数据一格都不许改，挡门就报出来）、`scripts/player.gd`、`scripts/world_view.gd`、`scripts/main.gd`、`assets/**`、`docs/**`（除反馈）。

**纪律**：不 push；`git add <明确路径> && git commit -- <明确路径>`，一次一条；禁 `commit -a` / `amend` / `reset` / `stash` / `checkout --`；改完任何 PNG 要补 `--import`（本轮不改图）。

## 5. 环境

Godot：`D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe`

```cmd
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/<name>.gd > lab\_out_<name>.txt 2>&1"
```
然后 `Get-Content lab\_out_<name>.txt`（控制台 GBK，只认英文关键字）。`Start-Process -RedirectStandardOutput` 在本机报 Access denied，不要用。