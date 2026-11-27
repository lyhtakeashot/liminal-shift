# 美术 / 音乐生成卡（你在自己的会话里跑）

> lead 出卡 2026-11-27 14:20（14:35 修订：单位改「格」+ 音乐模型结论纠正）· 对应流程表 N1 / S1 / X1
> **单位铁律：本卡一律用「格」，1 格 = 32 px。** 成品的规格是「1 格见方」，不写 32×32。
> **这条线是并行线：不解锁任何东西，但也不占关键路径**。地图 / NPC / 接线照旧由我在主会话推进。
> 你在自己的会话里跑生成，是因为出图出音乐要排队等，而排队的时间不该占着主会话。

---

## §0 优先级（按这个顺序做，做完一件再下一件）

| 顺序 | 做什么 | 数量 | 为什么是这个顺序 |
|---|---|---|---|
| **1** | NPC 立绘 | 6 张 | **唯一有硬依赖的美术**：N2 的 NPC 系统在等它，没有图就只是「空气在说话」 |
| **2** | itch 封面 | 1 张（可 2 选 1） | 提交物的门面，评委第一眼看到的就是它；不占任何代码 |
| **3** | 五段环境音乐 | 5 段 | 选做 X1，**砍单第一个**。生成不花我们的时间，但接线要花 A1 的时间 |

> 顺序 3 的真话：音乐不是「生成了就一定赚」。生成免费，但把它接进游戏要改 `audio.gd` + 加切帧交叉淡化，那是 A1 的额外风险。**所以先做 1、2，音乐等我说「有余量」再动。**

---

## §1 模型怎么选（2026-11-27 查证，控制台为准）

### 1.1 图像（6 张立绘 + 封面）

| 优先级 | 模型名 | 说明 |
|---|---|---|
| **首选** | `qwen-image-3.0` | 指令跟随最好，白底/全身/朝向这类硬约束最听话 |
| 更细但更慢 | `qwen-image-3.0-pro` | 细节多，但像素风反而容易画脏，**不建议**用于 1 格见方的素材 |
| 备用 | `wan2.2-t2i-flash` | 快、便宜；指令跟随弱一些，白底容易不干净 |

来源：[百炼 图像生成模型列表](https://help.aliyun.com/zh/model-studio/model-list-image-generation/)

**三条硬规则：**

1. **6 张必须同一个模型**，中途不换（换了就是六个画师）。
2. **同一段风格前缀**，只换人设句。
3. **先只跑 W1 一张**，交给我验「缩到 1 格见方（32×32，与主角同高）还认得出是谁」；我点头再跑剩下 5 张。
   > 一次跑 6 张的代价是：如果风格跑偏，6 张全废，你还要重排一次队。

### 1.2 音乐（5 段环境 loop）——你问的 `qwen-audio-3.0-tts-plus` / HappyHorse 都不行

**先答你的两个候选，都不合适，原因很硬：**

| 你提的 | 它到底是什么 | 为什么不行 |
|---|---|---|
| `qwen-audio-3.0-tts-plus` | **TTS 语音合成**（[百炼 Qwen-Audio-3.0-TTS](https://baike.baidu.com/item/Qwen-Audio-3.0-TTS/68320403)：文本 → 人声朗读，管语气/方言） | 它只会「说话」。输入提示词它给你一段人声朗读，不是环境音，更不是 loop。**一句也用不上**（我们的对白是文字，没有配音需求） |
| HappyHorse 1.0（快乐马） | **视频生成**（[happy-horse.art](https://happy-horse.art/zh/)：15B 原生音视频联合生成，出的是视频帧 + 同步音轨） | ①出的是 mp4 不是音频文件；②它的音轨是跟着画面走的一次性声音，剪不出 32 秒无缝 loop；③**API 还是「即将上线」**，现在根本调不到 |

**我上一版卡里写的 `Fun-Music` 也写错了，纠正**：百炼的百聆音乐大模型（[fun-music-v1](https://www.alibabacloud.com/help/zh/model-studio/fun-music-v1)）是**歌手模型**——输入创作要求或歌词，出「整首男/女声演唱的中文或英文歌曲」。我们要的是「无人声、无鼓、无旋律的 90 秒环境底噪」，**方向正好相反**。就算你控制台里有它也**不要用**。

**真正可行的三条，按性价比排序：**

| 顺位 | 路径 | 成本 | 说明 |
|---|---|---|---|
| **1（推荐）** | **CC0 素材库直接拿** | 0 元 / 30 分钟 | [freesound](https://freesound.org)（筛 CC0）、[OpenGameArt](https://opengameart.org)、Pixabay。挑 5 段「乡村/风声/水声/工地/空旷」氛围，回来我剪 loop。**版权零风险，比赛合规** |
| 2 | 程序合成 | 0 元 | 我们已有 13 条环境底噪在跑（五帧都盖住了），再按年代调低通/加混响即可 |
| 3 | Suno / Mureka（付费档） | 约 10 美元/月 | 能出 instrumental，但它们是「写歌」模型，大概率给你一首有 beat 有发展段的曲子——**要它做「没有旋律」比做「有旋律」难**，还得后期砍。110 小时里不建议赌 |

> **我的判断：X1 直接砍。** 用现有 13 条底噪 + CC0 补两段就够参赛了。省下的时间给 N2（NPC 系统）和你那张立绘的验收。
> 如果你想试付费档，先告诉我，我不会拦，但它排在 N2 之后。
> 无论走哪条，itch 页面都要写明音乐来源（AI 生成 / CC0 素材名）。

---

## §2 立绘：6 张（复制整段，一段一张）

### 通用参数（6 张全部一样）

```
模型   qwen-image-3.0
尺寸   1024×1024（正方形——成品是「1 格见方」，方图才能整张等比缩，不用裁两侧）
背景   纯白 #FFFFFF（便于我按阈值抠 alpha）
姿态   全身、脚不裁、3/4 侧身朝左、居中
不要   文字 / 边框 / 地面阴影 / 第二个人 / 半身 / 左上角水印
```

> **为什么必须正方形**：成品是 1×1 格。如果你给它竖图（768×1024），我后处理要裁掉两侧，构图会变、人物会被切。方图进来、方图缩下去，一步到位。

### 2.1 W1 · 农妇甲（1926 / 1951 / 1976）

```
pixel art, 16-bit era, chinese rural village, muted earthy palette with muted blue and grey, limited color palette, hard pixel edges, no anti-aliasing, no dithering gradients, full body standing character, three-quarter side view facing left, simple flat colors, clear silhouette, no outline glow, no text, no border, no ground shadow, solid pure white background, centered, full figure head to toe, square composition,
an elderly chinese peasant woman in her fifties, dark blue cotton jacket with faded patches, grey cloth headscarf tied at the back, wide cloth trousers, cloth shoes, hands clasped in front of her waist, slightly hunched back, weathered calm face, thin lips
```

### 2.2 W2 · 农妇乙（1926 / 1951 / 1976）

```
pixel art, 16-bit era, chinese rural village, muted earthy palette with muted blue and grey, limited color palette, hard pixel edges, no anti-aliasing, no dithering gradients, full body standing character, three-quarter side view facing left, simple flat colors, clear silhouette, no outline glow, no text, no border, no ground shadow, solid pure white background, centered, full figure head to toe, square composition,
a middle-aged chinese peasant woman in her forties, indigo blue jacket, sleeves rolled up, hair in a low bun with a wooden hairpin, apron tied at the waist, cloth shoes, one hand resting on her hip, upright posture, sun-darkened face, plain expression
```

### 2.3 M1 · 男声甲（1926 / 1951 / 1976）

```
pixel art, 16-bit era, chinese rural village, muted earthy palette with muted blue and grey, limited color palette, hard pixel edges, no anti-aliasing, no dithering gradients, full body standing character, three-quarter side view facing left, simple flat colors, clear silhouette, no outline glow, no text, no border, no ground shadow, solid pure white background, centered, full figure head to toe, square composition,
an elderly chinese farmer in his sixties, dark grey padded cotton jacket, cloth belt at waist, short cropped grey hair, deep wrinkles, holding a bamboo pipe in one hand, slightly bowed shoulders, worn cloth shoes, calm tired face
```

### 2.4 M2 · 男声乙（1926 / 1951 / 1976）

```
pixel art, 16-bit era, chinese rural village, muted earthy palette with muted blue and grey, limited color palette, hard pixel edges, no anti-aliasing, no dithering gradients, full body standing character, three-quarter side view facing left, simple flat colors, clear silhouette, no outline glow, no text, no border, no ground shadow, solid pure white background, centered, full figure head to toe, square composition,
a middle-aged chinese farmer in his forties, faded blue work jacket, cotton trousers rolled to ankle, straw hat pushed back on his head, bare forearms, straw sandals, standing straight with arms at sides, sunburnt square face, blunt expression
```

### 2.5 W3 · 2026 老太太

```
pixel art, 16-bit era, chinese rural village, muted earthy palette with muted blue and grey, limited color palette, hard pixel edges, no anti-aliasing, no dithering gradients, full body standing character, three-quarter side view facing left, simple flat colors, clear silhouette, no outline glow, no text, no border, no ground shadow, solid pure white background, centered, full figure head to toe, square composition,
an elderly chinese woman in her seventies in 2026, plain modern dark grey cardigan over a cotton shirt, short permed grey hair, reading glasses on a cord around her neck, dark trousers, soft walking shoes, both hands on a simple wooden walking stick, upright but frail posture, gentle lined face
```

### 2.6 M3 · 2026 年轻居民

```
pixel art, 16-bit era, chinese rural village, muted earthy palette with muted blue and grey, limited color palette, hard pixel edges, no anti-aliasing, no dithering gradients, full body standing character, three-quarter side view facing left, simple flat colors, clear silhouette, no outline glow, no text, no border, no ground shadow, solid pure white background, centered, full figure head to toe, square composition,
a young chinese man in his late twenties in 2026, dark navy casual jacket over a light t-shirt, straight-leg dark jeans, white sneakers, short modern haircut, thin black-framed glasses, phone in one hand at his side, relaxed stance, neutral calm face
```

> **6 段唯一的不同是最后那个人设句，前缀字母一字不改。** 前缀一变就是另一个画师，六个人会像从六个游戏里剪出来的。
> 原文出处：`docs/PROMPT-npc-art-gen.md`（那份是设定权威，本卡是可直接粘的执行版）。

---

## §3 封面（1 张，可选但如果时间允许就做）

**尺寸**：`1260×1000`（我缩到 itch 要求的 630×500）｜**构图**：横构图，人物小、环境大

```
pixel art, 16-bit era, wide horizontal key art, chinese rural village at dusk, muted earthy palette with dusty blue and warm grey, limited color palette, hard pixel edges, no anti-aliasing, no text, no logo, no border,
a single weathered stone boundary marker standing beside a dirt road in the foreground, a small village of tiled-roof houses in the middle distance, a slow river at the left edge, one tiny silhouette of a person walking away from the camera on the road, low sun behind thin clouds, long shadows, quiet and slightly melancholic, plenty of empty sky at the top
```

> 为什么留空天空：标题文字我后面自己排，图里出文字必然糊。
> 一次出 2 张给我挑，**不要超过 2 张**——封面不是关键路径。

---

## §4 音乐：5 段（默认不做；只有你选了 §1.2 第 3 条付费档时才用这段）

**每段都要满足**（这段后缀每段都拼在最后）：

```
instrumental only, no vocals, no choir, no lyrics, no drums, no percussion, no beat, no strong melody, no hook, sparse ambient texture, low dynamic range, calm and restrained, continuous, no fade in, no fade out, no ending cadence, 90 seconds
```

| 帧 | 年代 | 提示词正文（拼在通用后缀之前） |
|---|---|---|
| a1 | 1926 | `chinese rural village in 1926, pre-industrial, wide empty fields at dusk, distant wind through dry grass, a single bamboo flute far away, slow minor pentatonic phrases with long silences` |
| a2 | 1951 | `chinese rural village in 1951, collectivization era, low erhu drone, faint distant human murmurs, occasional far-off hammering, restrained and slightly uneasy` |
| a3 | 1976 | `chinese rural village in 1976, grain station and water mill, slow wooden waterwheel creak used as texture, low stone mill throb, muted and tense, organic but mechanical` |
| a4 | 2001 | `chinese rural village in 2001, a new concrete ring road being built, faint acoustic guitar harmonics, a distant bicycle bell once, warm but hollow, nostalgic` |
| a5 | 2026 | `chinese rural village in 2026, emptied village awaiting demolition, almost silent, wind through power lines, faint electrical hum, one distant dog bark, a single sustained low string note, desolate and minimal` |

> **为什么每段 90 秒而不是 30 秒**：模型给不出干净的循环点，我要从中间剪 32 秒再做 1 秒交叉淡化。素材太短就没有可剪的中段。
> **为什么禁鼓禁旋律**：这类游戏最怕「好听但循环到第三遍就烦」。宁可像环境噪声，也不要像一首歌。

---

## §5 交付（路径写死，别自己改）

| 产物 | 放哪 | 命名 |
|---|---|---|
| 立绘图 | `assets/npc_raw/`（新建目录，**已 gitignore**） | `w1_farmer_wife_a.png`、`w2_farmer_wife_b.png`、`m1_farmer_old.png`、`m2_farmer_mid.png`、`w3_old_lady_2026.png`、`m3_young_man_2026.png` |
| 封面 | `assets/art_raw/`（新建目录，**已 gitignore**） | `cover_a.png`、`cover_b.png` |
| 音乐 | `assets/music_raw/`（新建目录，**已 gitignore**） | `a1_1926.wav` … `a5_2026.wav`（原始 WAV 即可，我转 OGG） |

> 三个 raw 目录我刚刚加进 `.gitignore` 了（第 70 行起）。**原图/原始音频不进 git**，只有我后处理过的 1 格见方 PNG 和 OGG 才入库。

---

## §6 不许做的事

1. **不碰** `data/`、`scripts/`、`_mdtest/`、`project.godot`、`assets/village/`、`assets/audio/`。
2. **不 git add / commit / push**。产物落盘就行，入库由我在主会话做（而且只有你明确说「可以传」时才 push）。
3. **不换模型、不换平台**做同一批图；控制台里没有的模型就是没有，回报，不要自己开通付费。
4. 出图**不带任何文字**（标题、水印、签名都不行），文字会糊成一团像素。
5. 判断不了的事**回报我**，不要自己扩大范围。

---

## §7 每次跑完给我的回报（一句话格式）

```
第 N 批：模型=xxx，出图 N 张 / 出曲 N 段，路径=assets/xxx/，废掉的 N 张（原因），存疑=xxx
```

我按**文件**验收，不看会话自述。所以会话断了、被终止了都没关系——产物在盘上就是成果，我重新派一个会话接着跑就行。