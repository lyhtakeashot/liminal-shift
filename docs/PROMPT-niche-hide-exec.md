# 任务书：暗龛在「得知之前」不可见

> 用户 2026-11-29 16:08 原话：「在获取到暗龛的信息之前，暗龛不能显现出来，这点做了吗」
> 现状：**没做**。磨坊 A2/A3 的「墙基暗龛」是一件普通家具，玩家进屋就能看见、能检视。

## 0 一句话

让「墙基暗龛」变成**条件渲染**：玩家拿到「磨坊账桌」这条线索之前，它**不画、不可检视、不挡路**；拿到之后正常出现。

## 1 数据层（`_ref/houses/houses_data.json`）

两处 `"name": "墙基暗龛"`（`mill_a2`、`mill_a3` 的 `furniture` 数组，`rect:[1,1,1,4]`）各加一个键：

```json
"hidden_until": "<账桌在这栋房子的 evidence key>"
```

- 只加键，**不许动 rect / name / note / 其它任何字段**，不许重排数组。
- `hidden_until` 的值必须是 `EvidenceStore.furniture_key(house_id, "账桌")` 的返回值。**先打印出来确认**再写进 json，别手拼。

## 2 逻辑层

### 2.1 `scripts/house_shape.gd`

`furniture_rects()`（约 :489）与 `hotspots()`（约 :395）在遍历 furniture 时，先判：

```
if fd.has("hidden_until") and not EvidenceStore.is_collected(String(fd["hidden_until"])): continue
```

- 两处都要判：只过滤 hotspots 会让它隐形但仍挡住路；只过滤 rects 会让它隐形但还能按 E 检视。
- **不许**在这里写死 `"墙基暗龛"` 字符串，一律走 `hidden_until` 字段（将来别的隐藏物直接加字段即可）。

### 2.2 `scripts/world_view.gd` —— 你不要碰

它吃的是 `house_shape` 的输出。若实测发现它另有独立遍历家具的路径，**停下来写进 FEEDBACK**，不要改这个文件（lead 同时在改它）。

## 3 玩家怎么得知（必须给提示，否则永远找不到）

`scripts/house_shape.gd` 的 `const CLUE_TEXTS`，磨坊（`mill_a2` / `mill_a3`）里「账桌」那两条文案，**末尾各加一句**（中文，只加不加删）：

> 西墙那块砖比别处新一截，敲上去是空的。

`scripts/l10n_en.gd` 补上对应英文（键＝加句前的完整中文原文；值＝加句后的完整英文）。

## 4 门禁（新建 `_mdtest/niche_hidden_check.gd`）

| 编号 | 断言 |
|---|---|
| N1 | 未收集时，`mill_a2`/`mill_a3` 的 `hotspots()` 里没有任何标题含「暗龛」的点 |
| N2 | 未收集时，`furniture_rects()` 里没有 `name=="墙基暗龛"` 的条目 |
| N3 | 收集后，N1/N2 两条都出现，且 rect 仍是 `[1,1,1,4]` |
| N4 | 未收集时，其余家具条数与收集后**只差 1**（证明只过滤了它） |
| N5 | 测试结束把 `EvidenceStore` 还原到测试前状态，**仓库里不许留下 dirty 的 `_mdtest/_evidence_test.json` 或 `.evidence_archive.json`** |

跑法（本机唯一可用姿势）：

```
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/niche_hidden_check.gd > lab\_out_niche.txt 2>&1"
```

必须自己跑通并贴原始输出：`niche_hidden_check`、`asset_draw_check`、`furniture_solid_check`、`l10n_check`、`greybox_check`（基线 `standable=9665 to_a5=8177 blocked=[145,155,793,395]` **逐位不变**）、`scene_bake_check`（`3064/0`）。

## 5 纪律

- 白名单：`_ref/houses/houses_data.json`、`scripts/house_shape.gd`、`scripts/l10n_en.gd`、`_mdtest/niche_hidden_check.gd`(+`.uid`)、`docs/FEEDBACK-niche-hide.md`。
- **禁**：碰 `scripts/world_view.gd`、`scripts/main.gd`、`data/frames.json`、`scripts/*.gd.uid` 之外的任何文件；`git push`；`commit -a` / `amend` / `reset` / `rebase` / `stash` / `checkout --`。
- 一次提交一条命令：`git add <路径> && git commit -m "<msg>" -- <路径>`，提交后 `git rev-parse HEAD:<path>` 核验。
- 改完 js/JSON 后跑 `lab/_enc_probe.py`，必须 `bad=0`。
- 反馈写 `docs/FEEDBACK-niche-hide.md`：做了什么、N1–N5 原始输出、你拿不准的、你发现但没动的。