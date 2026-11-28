# docs/ 索引

本目录只放**还在生效**的文档。已交付、已验收的批次记录全部在 `_archive/`（不删，只归档）。

## 顶层文件（15 个，都在生效）

| 文件 | 作用 | 更新纪律 |
|---|---|---|
| `剩余工作流程表.md` | **唯一排期依据**：P0–P4 任务、写者锁、砍单顺序、验收门禁 | lead 独占写 |
| `待解决事项.md` | 长期问题台账（缺口、已知债、待裁定） | 随时随地增补 |
| `HANDOFF.md` | 项目总交接（架构、模块、踩过的坑） | 换人/换会话时更新 |
| `SUBMISSION.md` | 比赛提交物清单与 itch 页面文案 | S1 阶段定稿 |
| `story.md` | 剧情正文（**`scripts/diary_texts.gd` 从这里抽取，路径被代码硬引用，不许改名搬走**） | 改剧情只改这里 |
| `npc.md` | 六个人物 + 旁听台词（台词逐字来源） | 改台词只改这里 |
| `house-spec.md` | 房屋规格（族、图组、门洞、家具位） | 加房屋族时更新 |
| `操作手册.md` | 玩家侧键位与玩法说明 | 键位变了就改 |
| `地图视觉口径.md` | 地图层级、配色、瓦片口径 | 地图风格基准 |
| `地图元素清单.md` | 五帧元素对照（河/路/建筑/热点） | 加形状时更新 |
| `配音台词卡-豆包.md` | 28 条配音的场景/说话人/台词对照 | 重配音时对照 |
| `art-assets-a1a3.md` | A1–A3 美术清单与命名 | 美术定稿记录 |
| `ART-MAPPING-classmate.md` | 同学素材 → 游戏内 id 的映射 | 接新素材时更新 |
| `ART-MAPPING-remain.md` | 75 张源图的三档分类（能接 / 接不了 / 待定） | F3 产出，接图依据 |
| `diary-markup.md` | 日记富文本四个标记的语法与实测定稿参数 | 改日记排版时对照 |

## `_archive/2026-11/` 结构

| 子目录 | 内容 |
|---|---|
| `prompts/` | 所有已交付的 `PROMPT-*-exec.md` 任务书（60 个） |
| `feedbacks/` | 对应的 `FEEDBACK-*.md` 执行反馈（61 个，**验收证据在这里**） |
| `handoffs/` | 旧交接与旧 `RESUME-*.md`（11 个） |
| `decisions/` | 方法论与决策稿：`DECIDE-*`、`PROMPT-overseer`、`PROMPT-lead-discipline`、stardew/pseudo3d/32px 早期方案（13 个） |
| `art/` | 美术缺口与构建记录：`ART-GAP-*`、`BUILD-*`、`REPORT-*`、`VERIFY-*`（16 个） |
| `misc/` | 旧的 `ART-HANDOFF-*` |
| `_backup/`、`_mapfix_shots/` | 历史备份与截图 |

## 归档规则（以后按这个走）

1. 一个批次**交付并验收通过**之后，把 `PROMPT-xxx.md` 和 `FEEDBACK-xxx.md` 一起 `git mv` 到 `_archive/<年月>/prompts|feedbacks/`。
2. 归档前在 `剩余工作流程表.md` 里确认该行已标记完成 —— 表里是权威，归档只是把过程文件收走。
3. **代码注释里引用过的文档**（`story.md`、`diary-markup.md`、`npc.md`、`ART-GAP-A4A5.md`）搬家前先 grep `scripts/`、`_mdtest/`、`lab/`，确认没有运行时读取。
4. 根目录 `README.md` 是给比赛评委看的，与本文件无关。