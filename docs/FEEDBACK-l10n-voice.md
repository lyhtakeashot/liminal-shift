# 英文配音轨（24 条）交付与反馈

2026-11-29 · 执行：en-voice 子 agent · 规格：`docs/PROMPT-l10n-exec.md` §0/§2/§3
本版按 lead 2026-11-29 的「音色按**说话人**分配」重做（上一版是一场景一个音色）；
同日晚 `en-text` 改完 12 条英文文案后又补了一次重配，现在**字幕与音轨逐字一致**。

## 一、结果

24 条已落地、导入，其中 12 条按新文案重配；门禁**全绿**（5 条 WARN，其中 1 条是
L7 对两句短感叹句的误报、4 条是发音估算法自身的「两种算法对不上」，按设计只记不判红，见第五节）。

```
lab\_run.cmd lab\_out_l10n_voice.txt --path . -s res://_mdtest/l10n_voice_check.gd
→ L10N_VOICE_CHECK_DONE fails=0 warns=5
   [PASS] L1/L2/L3(峰值+首尾)/L3b/L4/L5×4/L6×4
   [PASS] L6a 音色映射与期望表一致（24 行）
   [PASS] L6b 同一 zone 甲乙 md5 不同（12 对）
   [PASS] L6c 每行 F0 与该音色参考值差 ≤35%（24 行）
   [WARN] L7 ×2：a3_field_3 / a4_site_1 句首有 300ms+ 内部停顿（误报，见第五节）
   [WARN] L6c ×4：低音男声两条算法互差 11–33%，判「不可测」不当红

lab\_run.cmd lab\_out_wire.txt --path . -s res://_mdtest/audio_wire_check.gd
→ AUDIO_WIRE_CHECK_DONE fails=0 warns=0

lab\_run.cmd lab\_out_l10n_check.txt --path . -s res://_mdtest/l10n_check.gd
→ L10N_CHECK_DONE fails=0      （L1a：英文模式 243 条文案无 CJK / 无空值）
```

- 落地：`assets/audio/voice/en/<scene>_<i>.wav` × 24 + `.wav.import`（`compress/mode=0` 无损 PCM）
  \+ `voice_map.json`（每行实际用的音色 ID，L6a 拿它对账）。
- 22050Hz / 单声道 / 16bit PCM，峰值 0.8500，首尾样本 ≤0.00003，总时长 57.8s（0.57–4.63s）。
- 上一版被点名的症状已消失：`a5_road_2`/`a5_road_3` 不再字节相同（老年女 246Hz vs 老年男 115Hz，md5 也不同）。

## 二、音色分工（按说话人，偶数 i = A，奇数 i = B）

| zone | 人物 | A 音色 | B 音色 |
|---|---|---|---|
| a1_bang | W1 农妇甲 / W2 农妇乙 | 温柔女声 | 电商直播女 |
| a2_well | W1 / W2 | 温柔女声 | 电商直播女 |
| a3_field | W1 / W2 | 温柔女声 | 电商直播女 |
| a2_field | M1 / M2 农人 | 沉稳男声 | 老年男声 |
| a4_site | M1 / M2 | 沉稳男声 | 老年男声 |
| a5_road | W3 老妇 / M3 老汉 | 老年女声 | 老年男声 |

映射写在 `lab/_voice_gen.py` 的 `VOICE_MAP`（**台词表 JSON 一个字没改**，文案归 `en-text` 线；
表里旧的 `voice` 字段已不使用）。

## 三、流水线（可复现）

0. **文案同步** `python lab/_l10n_sync_voice.py [--write]`：按 `zh` 去权威表
   `scripts/l10n_en.gd` 查新英文，写回 `lab/_voice_en_lines.json` 的 `en` 字段，打印
   `CHANGED <key>` / `MISSING <key>`。查不到的**不猜**，列出来交给人。
   （本轮 24 行：12 行变、12 行不变、0 行查不到。）
1. **生成** `python lab/_voice_gen.py`（`--dry` / `--only <zone>` / `--keys <scene_i,...>` 可选）：
   读 JSON → 剥 `A:`/`B:` 前缀 → 按说话人查音色 → `node qwen-media.mjs tts ...`
   （权益 MCP，不扣积分，日志 `lab/_tts_gen.log`）。`--keys` 只跑指定行——文本没变的行**不重跑**
   （同文本+同音色是确定性的，重跑只会得到同一份字节，白等一轮）。
2. **后处理** `python lab/_voice_en_post.py [--write]`：ffmpeg → 22050/单声道/s16 →
   `silenceremove` 掐首尾静音（-45dB / 20ms）→ 起音 10ms 淡入 → **收尾 5ms 淡出** → 峰值归一 0.85。
   本批 TTS 原始峰值 0.113–0.955（增益 −1.3 ~ +17.6dB）；做音高变换（`asetrate`）在本版**没有用**
   （音色已分开，再加就是二次改声）。`--write` 同时落 `voice/en/voice_map.json`。
3. **导入** `lab\_run.cmd lab\_out_import.txt --headless --path . --import`；Godot 4.7 默认导 QOA
   （`compress/mode=2`，有损），必须逐个改回 `compress/mode=0` 再导一次。已有的 `.import`
   会保留 `mode=0`——第二轮重配后复查仍是 24/24。
4. **接线** `scripts/audio.gd`：`voice_path()` 按 `L10n.is_en()` 选 `voice/en/`（缺该条回退中文），
   `VOICE_PEAKS_EN` 24 条兜底，缓存 key 带语言前缀。

> 为什么加「收尾 5ms 淡出」：-45dB 掐静音会留下一点残响，本批有两条尾样本到 0.0201/0.0208，
> 撞上 L3 的 `|x|≤0.02`。5ms 听不出来，尾巴被压到 ≤0.00003。

## 四、24 条实测（2026-11-29 第二次重配后）

`en-text` 把 12 条英文文案改完后，音轨只重生了**内容变了的 12 条**（其余 12 条字节未变，
没有白跑额度）。「本批」列标出哪些是新配的；文案列与 `scripts/l10n_en.gd` 逐字一致
（`A:` / `B:` 前缀是给字幕标说话人的，送 TTS 前被 `^[AB]:\s*` 剥掉）。

| 场景 | # | A/B | 音色 | 英文文案（与 `l10n_en.gd` 一致） | 时长 s | 峰值 | RMS | 本批 | 首/尾样本 |
|---|---|---|---|---|---|---|---|---|---|
| a1_bang | 0 | A | 温柔女声 | A: The Shens paid thirty silver dollars. | 2.07 | 0.8500 | 0.155 | 沿用 | +0.00000 / +0.00000 |
| a1_bang | 1 | B | 电商直播女 | B: Thirty? That's not nothing. | 2.30 | 0.8500 | 0.080 | 沿用 | +0.00000 / +0.00000 |
| a1_bang | 2 | A | 温柔女声 | A: They did right by them. The Lus accepted. | 2.69 | 0.8500 | 0.117 | 重配 | +0.00000 / +0.00000 |
| a1_bang | 3 | B | 电商直播女 | B: Good that they took it. Not many pay up these days. | 2.47 | 0.8500 | 0.129 | 沿用 | +0.00000 / +0.00000 |
| a2_well | 0 | A | 温柔女声 | A: You remember the great flood, the fifteenth year of the Republic? | 3.50 | 0.8500 | 0.117 | 重配 | +0.00000 / +0.00000 |
| a2_well | 1 | B | 电商直播女 | B: I do. Took a young man from the Lu family. | 3.00 | 0.8500 | 0.115 | 沿用 | +0.00000 / +0.00000 |
| a2_well | 2 | A | 温柔女声 | A: That's how he went, they say. | 1.38 | 0.8500 | 0.137 | 沿用 | +0.00000 / +0.00000 |
| a2_well | 3 | B | 电商直播女 | B: That's how. Water doesn't knock. It just comes. | 3.22 | 0.8500 | 0.112 | 重配 | +0.00000 / +0.00003 |
| a2_field | 0 | A | 沉稳男声 | A: Two families at the west end went at each other over the boundary. | 3.51 | 0.8500 | 0.134 | 沿用 | +0.00000 / +0.00000 |
| a2_field | 1 | B | 老年男声 | B: Hoes? Did they do time for it? | 2.35 | 0.8500 | 0.172 | 重配 | +0.00000 / +0.00000 |
| a2_field | 2 | A | 沉稳男声 | A: They did. Afternoon of the third. Wang swung first. | 3.68 | 0.8500 | 0.121 | 沿用 | +0.00000 / +0.00000 |
| a2_field | 3 | B | 老年男声 | B: Three years, sentenced on the spot. Witnesses and all the evidence. | 4.63 | 0.8500 | 0.136 | 重配 | +0.00000 / +0.00000 |
| a3_field | 0 | A | 温柔女声 | A: Who still remembers those days? | 1.58 | 0.8500 | 0.168 | 重配 | +0.00000 / +0.00000 |
| a3_field | 1 | B | 电商直播女 | B: My father said something once, about the Lu family... | 2.22 | 0.8500 | 0.112 | 沿用 | +0.00000 / +0.00000 |
| a3_field | 2 | A | 温柔女声 | A: Said what about them. The field isn't finished. | 2.60 | 0.8500 | 0.108 | 重配 | +0.00000 / +0.00000 |
| a3_field | 3 | B | 电商直播女 | B: Yeah, fair enough. | 1.16 | 0.8500 | 0.104 | 重配 | +0.00000 / +0.00000 |
| a4_site | 0 | A | 沉稳男声 | A: Seems there's something under this foundation. | 3.06 | 0.8500 | 0.152 | 沿用 | +0.00000 / +0.00000 |
| a4_site | 1 | B | 老年男声 | B: What kind of something? | 1.39 | 0.8500 | 0.164 | 重配 | +0.00000 / +0.00000 |
| a4_site | 2 | A | 沉稳男声 | A: That's what the old people say. Don't dig deep on the west side. | 3.27 | 0.8500 | 0.134 | 沿用 | +0.00000 / +0.00000 |
| a4_site | 3 | B | 老年男声 | B: Then just don't dig. | 1.84 | 0.8500 | 0.128 | 重配 | +0.00000 / +0.00000 |
| a5_road | 0 | A | 老年女声 | A: This junction keeps caving in. | 2.02 | 0.8500 | 0.125 | 沿用 | +0.00000 / +0.00000 |
| a5_road | 1 | B | 老年男声 | B: Patched every year, caved every year. | 2.62 | 0.8500 | 0.137 | 沿用 | +0.00000 / +0.00000 |
| a5_road | 2 | A | 老年女声 | A: Cursed. | 0.57 | 0.8500 | 0.170 | 重配 | +0.00000 / +0.00000 |
| a5_road | 3 | B | 老年男声 | B: Bad luck. | 0.69 | 0.8500 | 0.201 | 重配 | +0.00000 / +0.00000 |

合计 57.8s；时长 0.57–4.63s；峰值 0.8500（全表一致）；TTS 原始峰值 0.113–0.955。

峰值全是 0.8500 是流水线归一的结果（`VOICE_PEAKS_EN` 里 24 个 0.849976 同理）。
上一版 `a3_field_3` 只有 0.43s（「Fair enough.」念得又快又短），新文案
「Yeah, fair enough.」变成 1.16s，节奏问题自然消失；`a5_road_2/3` 拆成
「Cursed.」/「Bad luck.」后仍是两条不同的音频（0.57s / 0.69s，md5 不同）。

## 五、门禁口径：L6a / L6b / L6c 三条各管什么

| 检查 | 硬度 | 管什么 | 为什么这样定 |
|---|---|---|---|
| **L6a** 音色映射 | 硬 | `voice/en/voice_map.json` 与内联期望表逐行一致（24 行） | Godot 侧没法从音频反推「用了哪个音色」，所以由流水线记下、测试对账。这条直接拦「老汉配成老太太」这类映射错误，不依赖任何声学测量 |
| **L6b** 甲乙 md5 | 硬 | 同一 zone 的 `lines[0]` / `lines[1]` 音频 md5 必须不同（12 对） | 兜「同文本 + 同音色 = 同一份字节」——上一版 `a5_road_2/3` 就是被这条抓出来的 |
| **L6c** F0 对齐音色参考 | 硬（±35%） | 每行 F0 中位数与该行音色的参考值比，超 35% 判红；自相关/倒谱互差 >10% 时判「不可测」，只 WARN | 参考值来自 `lab/_tts_probe/*.wav` 五个校准句；这条拦的是「配错人/配错性别」这种 2 倍级错误 |

### 为什么不用「同 zone 甲乙逐条 F0 差 ≥8%」（2026-11-29 实测后废掉的口径）

1. **同一副嗓子换一句话，F0 中位数实测会飘 20–42%**：温柔女声 206→269Hz、沉稳男声 128→176Hz、
   老年男声 115→163Hz。`a4_site_2/3` 配音完全正确（沉稳男 vs 老年男，校准句差 18%），
   只因「Then don't dig at all.」这句语调飘到 163Hz，逐条比就成了 2.9% → 纯误报。
2. **温柔女声(209–221Hz) 与 电商直播女(224–233Hz) 在同一句上只差 5–6%**，是音高双胞胎，
   逐条比永远过不了 8%。
3. 结论：逐条比量的是**句子语调**，不是**说话人身份**。所以改成 L6a（映射对不对）+
   L6c（跟自己的音色参考对不对），**只拦 2 倍级错配，不追求声学精细区分**。

### L6c 的两个已知边界

- **阈值守 35%**（lead 定的值）。曾经需要放宽到 45%：`a4_site_3`（老年男声，旧文案
  「Then don't dig at all.」）两套算法一致读到 162Hz，比该音色参考 118Hz 高 38%——TTS 把感叹句
  念高了（谐波梳状拟合也给 178Hz，不是倍频误判），而**同文本 + 同音色重生 = 同一份字节**
  （这个 TTS 是确定性的，已验证），重生救不回来。**这一轮 `en-text` 把文案改成
  「Then just don't dig.」后，同一条降到 152Hz / +29%，越线消失，阈值已改回 35%**；
  现在非 WARN 行里最大偏差是 29%，余量够。
- **4 行记 WARN 而非 PASS**：`a2_field_0/2`、`a4_site_0/2`（都是低音男声）自相关与倒谱互差
  11–33%，句子中途音高变化大，两种估算法在这个音区不稳。按设计「不可测」只 WARN，不当硬红。

### L7（句首前缀守卫）本轮的两条误报

L7 查「前 0.42s 内有没有 ≥150ms 的静音断裂」，本意是抓「把 `A:` / `B:` 字母念出来」。第二轮重配后
它报了 `a3_field_3`（0.28s 处 342ms）与 `a4_site_1`（0.16s 处 319ms）。这两条**不是前缀**：

- 送 TTS 的文本由 `lab/_voice_gen.py` 打印过，就是 `Yeah, fair enough.` 和
  `What kind of something?`，前缀在调用前已被 `^[AB]:\s*` 剥掉，TTS 没有字母可念；
- 两处停顿的位置正好是逗号 / 短语边界（「Yeah,｜fair enough.」「What｜kind of something?」），
  是短感叹句的正常气口。

所以 L7 保留为 WARN、不影响门禁结论；真正的判据是「送进去的文本已经剥过前缀」这件事由流水线保证，
L7 只是事后兜底。（上一版带前缀那批 24 条的断裂起点集中在 0.26–0.40s、断裂长度 240–760ms，
与本轮这两条的形态无法纯粹用长度区分，故不宜把 L7 提成硬红。）

### L6c 逐行实测（acf = 自相关，ceps = 倒谱，mid = 两者中值作为本行 F0）

| 行 | 音色 | 参考 | acf | ceps | mid | 偏差 | 备注 |
|---|---|---|---|---|---|---|---|
| a1_bang_0 | 温柔女声 | 215 | 209 | 225 | 217 | 1% |  |
| a1_bang_1 | 电商直播女 | 229 | 246 | 242 | 244 | 7% |  |
| a1_bang_2 | 温柔女声 | 215 | 234 | 235 | 234 | 9% |  |
| a1_bang_3 | 电商直播女 | 229 | 247 | 233 | 240 | 5% |  |
| a2_well_0 | 温柔女声 | 215 | 231 | 253 | 242 | 13% |  |
| a2_well_1 | 电商直播女 | 229 | 232 | 231 | 231 | 1% |  |
| a2_well_2 | 温柔女声 | 215 | 268 | 272 | 270 | 26% | 偏高 |
| a2_well_3 | 电商直播女 | 229 | 259 | 244 | 251 | 10% |  |
| a2_field_0 | 沉稳男声 | 138 | 128 | 161 | 144 | 5% | 两法互差 26% → WARN |
| a2_field_1 | 老年男声 | 118 | 134 | 125 | 129 | 10% |  |
| a2_field_2 | 沉稳男声 | 138 | 176 | 195 | 185 | 35% | 两法互差 11% → WARN |
| a2_field_3 | 老年男声 | 118 | 116 | 111 | 114 | 3% |  |
| a3_field_0 | 温柔女声 | 215 | 259 | 263 | 261 | 22% | 偏高 |
| a3_field_1 | 电商直播女 | 229 | 234 | 227 | 230 | 1% |  |
| a3_field_2 | 温柔女声 | 215 | 235 | 226 | 231 | 7% |  |
| a3_field_3 | 电商直播女 | 229 | 245 | 235 | 240 | 5% |  |
| a4_site_0 | 沉稳男声 | 138 | 141 | 189 | 165 | 20% | 两法互差 33% → WARN |
| a4_site_1 | 老年男声 | 118 | 119 | 119 | 119 | 1% |  |
| a4_site_2 | 沉稳男声 | 138 | 158 | 189 | 174 | 26% | 两法互差 20% → WARN |
| a4_site_3 | 老年男声 | 118 | 153 | 152 | 152 | 29% | 偏高 |
| a5_road_0 | 老年女声 | 234 | 222 | 230 | 226 | 3% |  |
| a5_road_1 | 老年男声 | 118 | 116 | 120 | 118 | 0% |  |
| a5_road_2 | 老年女声 | 234 | 250 | 243 | 246 | 5% |  |
| a5_road_3 | 老年男声 | 118 | 115 | 116 | 115 | 2% |  |

读法：偏差列是 `|mid − ref| / ref`，门禁阈值 35%。除标「不可测」的 4 行（低音男声两法互差过大，
按设计只 WARN）外，其余 20 行最大偏差是 `a4_site_3` 的 29%——那条是老年男声念短促的
「Then just don't dig.」，语调抬高，属句子层面的正常现象，不是配错人。

### 音色参考 F0 的来源

同一句校准音 "The west side is not to be dug." 送每个音色各合成一次（`lab/_tts_probe/`、
`lab/_tts_probe2/`），两套独立算法各取中位数再取中间值：温柔 220.6/208.7、直播女 232.8/224.3、
老年女 232.0/235.3、沉稳男 137.8/137.1、老年男 117.3/117.9、英文女声 188.1/194.4、
电商直播男 141.6/142.9。

## 六、音色分工的决定（已按 lead 2026-11-29 定案执行）

原三选一（换 W2 音色 / 给 B 轨加音高 / 改判据）**采纳第三条**：不重生、不改声，改判定口径
（见第五节）。理由：判据原先量的是句子语调，不是说话人身份；`a5_road` 该改的已经改对
（老妇 257Hz / 老汉 118Hz，md5 也不同），再花额度重生收益为零。

## 七、我听不出来的地方（headless 无声卡）

能测：采样率/位深/声道、峰值、首尾样本、时长、内部静音位置（靠它抓到了前缀问题）、
F0 中位数（两套独立实现互校）。**不能测**，需要人耳：

1. 五个音色的实际听感（温柔 vs 直播女是不是听起来像两个人；老年男 vs 沉稳男的区别够不够）；
2. 疑问句是否真念成疑问（`a2_well_0`、`a2_field_1`、`a4_site_1`；`a3_field_0` 新版已补问号
   「Who still remembers those days?」）；
3. 专有名词 Shen / Lu / Wang 的读音；
4. 重音与停顿（`a2_field_3` 的 "on the spot"、`a1_bang_3` 长句尾）；
5. 语速与字幕节奏（57.8s vs 中文 72.6s，英文整体更快）；
6. 短感叹句的气口：`a3_field_3`（「Yeah, fair enough.」1.16s）、`a4_site_1`（「What kind of
   something?」1.39s）在句首 ~0.2–0.3s 处有一处 300ms+ 停顿（逗号/换气），L7 因此报了误报——见第五节；
7. `a5_road_2`「Cursed.」0.57s、`a5_road_3`「Bad luck.」0.69s，都很短，听感上会不会像被截断。

## 八、给 `en-text` 的清单（上一轮提的 10 条，已全部按建议改掉）

`en-text` 已改完 12 条文案，配音随之重配；下面是逐条对账（旧 → 新），供评审核对字幕与音轨：

| 条目 | 中文 | 旧英文（音轨曾是这句） | 新英文（现字幕 + 音轨） |
|---|---|---|---|
| a1_bang_2 | 陆家也认了 | The Lus took it. | **The Lus accepted.** |
| a2_well_0 | 民国十五年那场大水 | the fifteenth year | **the fifteenth year of the Republic** |
| a2_well_3 | 水嘛，说来就来 | Water doesn't knock. | **Water doesn't knock. It just comes.** |
| a2_field_1 | 判了几年？ | Did they get time for it? | **Did they do time for it?** |
| a2_field_3 | 人证物证都在 | Witnesses and all. | **Witnesses and all the evidence.** |
| a3_field_0 | 谁还记得 | Who still remembers the old days. | **Who still remembers those days?** |
| a3_field_2 | 提什么提。 | Said what. | **Said what about them.** |
| a3_field_3 | 也是。 | Fair enough. | **Yeah, fair enough.** |
| a4_site_1 | 什么东西？ | Something what? | **What kind of something?** |
| a4_site_3 | 那就别挖了呗 | Then don't dig at all. | **Then just don't dig.** |
| a5_road_2 | 邪门（甲） | Uncanny. | **Cursed.** |
| a5_road_3 | 邪门（乙） | Uncanny. | **Bad luck.** |

同步方式：`lab/_l10n_sync_voice.py` 按 `zh` 去 `scripts/l10n_en.gd` 查新值；本轮 12 变 / 12 不变 /
0 查不到（`a5_road` 甲乙分开后两句都在表里，没有需要人裁决的缺条）。

## 九、落点与纪律

- 新增：`assets/audio/voice/en/`（24 wav + 24 `.wav.import` + `voice_map.json`）、
  `_mdtest/l10n_voice_check.gd`（+`.uid`）、`lab/_voice_gen.py`、`lab/_voice_en_post.py`、
  `lab/_voice_f0_acf.py`、`lab/_voice_f0_ceps.py`、`lab/_voice_peaks_fft.py`、
  `lab/_l10n_sync_voice.py`（文案同步）、`lab/_voice_doc_table.py`（本文件的 §四 表生成）、
  `lab/_voice_en_lines.json`（台词与配音对照源，lead 指示入库）、本文档。
- 修改：`scripts/audio.gd`（`voice_path()` / `_voice_lang()` / `_voice_cache_key()` / `VOICE_PEAKS_EN` /
  `voice_ready_check()` 的 `lang` + `en` 子表）、`lab/_voice_gen.py`（新增 `--keys` 按行重生）。
- 未动：中文 28 条 wav、`scripts/hearsay.gd`、`scripts/l10n_en.gd`（读不改，归 `en-text`）
  及其他脚本；没有 push。
- 与本轨无关的既有红灯（供参考，均非本轨产生）：`audio_wire_check` 现在 fails=0；
  它上一轮的红（`data/frames.json` 缺 a4_field zone、`hearsay.gd:296` 的 `L10n.t` 在 `-s` 模式下
  preload 报 `Identifier not found`）已随 `scripts/l10n.gd` 落地而消失。