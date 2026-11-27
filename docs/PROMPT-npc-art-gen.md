# N1 · NPC 立绘生成执行文档（百炼控制台，6 张）

> lead 出卡 2026-11-27 14:58（**v3**，取代 v1/v2）· 对应 `docs/剩余工作流程表.md` 的 N1
> 执行人：用户（百炼控制台直出）　产出：`assets/npc_raw/` 里 6 张原图
> 总时长：第一张 10 分钟（含调参），剩下 5 张 20 分钟。

---

## 0. 为什么只出 6 张、且只出「站着的人」

游戏里 NPC 只有 **1 格见方（32×32 像素，和主角同尺寸）**，就是站在村里的一个人影。不需要动作、不需要表情、不需要 4 方向——朝向靠代码水平翻转。

**你出大图，我缩。** 直接让模型出 32×32 只会得到一团糊。所以这条路是：2048×2048 出图 → 我抠背景 → 再降到 32×32 → 限色 16 色。

---

## 1. 开工前：确认三件事

1. **登录阿里云百炼控制台**，进「模型广场 / 体验中心 → 图像生成」。
2. **搜一下文生图模型**，按下面优先级挑一个，**6 张必须全程用同一个**：

   | 优先级 | 模型 | 说明 |
   |---|---|---|
   | 1 | `qwen-image-3.0` | 指令跟随最好，推荐 |
   | 2 | `qwen-image-3.0-pro` | 更细，但**像素风容易画脏**，只在 1 不可用时用 |
   | 3 | `wan2.2-t2i-flash` | 快，但白底容易不干净，抠图会费劲 |

   控制台里搜不到某个名字就用当前能开的那个，**把实际用的模型名记下来告诉我**。

   > **2026-11-27 实测**：这次控制台默认给的是 `qwen-image-3.0-distill`（蒸馏版）。它**内容理解没问题**（人设全对），但**比例和像素风格不听话**——详见 §2.6。如果下拉里能选到不带 `distill` 的 `qwen-image-3.0`，那张更值得试一次。

3. **看一眼剩余额度**。控制台会显示免费额度/计费方式，先确认够跑 6~10 次（第一张可能要试 2~3 次）。

---

## 2. 参数（照填，别改）

| 项 | 值 |
|---|---|
| 尺寸 | **2048 × 2048**（方图，控制台只有这一个正方档位：2688×1536 / 2368×1728 / **2048×2048** / 1728×2368 / 1536×2688 / 自动。**别选「自动」**，它会按参考图推一个不确定的比例） |
| 张数 | **1 张 / 次**。不要一次要 4 张，第一张不对就是四张废 |
| 背景 | 纯白 `#FFFFFF`（提示词里已写死，抠图靠这个） |
| 姿态 | 站立全身，**侧身 3/4 朝左**（向右靠代码翻转） |
| **提示词智能改写 / prompt 扩写** | **必须关掉**。这是最容易踩的坑——开着的话它会把「pixel art」改写成「高清写实」，出来全是糊的半写实，风格直接崩 |
| 负面提示词（有就填） | `blurry, photorealistic, anti-aliased, gradient, dithering, text, watermark, border, ground shadow, multiple people, cropped, background scenery, low contrast` |
| seed（有就填） | 填一个固定值（比如 `42`）并记下来，6 张尽量用同一个 seed，风格更稳 |
| 参考图 | **留空，一张都不传**。这个模型没有「风格参考」通道，传图 = 图生图（`0 images = T2I, 1~3 images = I2I`），会把参考图当原图改写。理由见 §2.5③ |

---

## 2.5 三件必须说清楚的事（你问的三点）

### ① 像素风格：写了，而且写得很硬

六段提示词里每次都有这串（2026-11-27 v5 起）：`chibi pixel art sprite, 16-bit era ... SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height ... hard pixel edges, no anti-aliasing, no dithering gradients`。

**光写 `pixel art` 是不够的**——模型会理解成「给图片加像素滤镜」，出来是带马赛克的高清图，边缘还是软的。所以必须同时写 `no anti-aliasing`（别做抗锯齿）和 `no dithering`（别做网点渐变），这才是真像素风的两个技术特征。

### ② 星露谷画风：我**故意没写**，这不是漏

三个理由：

1. 模型看到「Stardew Valley」时，交出的常常是**农场景观插图**（带房子、田地、天空），不是一张干净的 32px 立绘。它是把游戏名当"场景题材"理解，不是当"画风参数"。
2. 星露谷是**暖色高饱和**，我们这条片子的底色是**低饱和土色**（1926 年的苍凉感全靠它，见流程表 §0）。写进去会把整条年代的调性拉偏。
3. 直接把商业游戏名写进提示词，出来的图有**复刻其角色造型**的风险，对参赛作品是隐患（GitHub Game Off 要求自制资产）。

替代做法：用**类型词**代替游戏名——`16-bit era` + `limited color palette` + `hard pixel edges` 这三个已经把「像素农场模拟」的画风语言说完了，而且不带版权指向。

如果你还是想要更接近星露谷的观感，正确做法不是改提示词，是**改我们的调色板**（六人共用一套 16 色），那在后期我做，不用模型操心。

### ③ 要不要喂已有素材：**不喂。这张图我做，你不用管。**

**先说结论：参考图那一栏留空，一张都不传。**

我上一版让你传，是错的，而且错得比较根本。这个模型/这个控制台**没有「风格参考」这种通道**——它的参考图就是**图生图**，报错原文自己说了：

> `0 images = T2I mode, 1~3 images = I2I mode`

也就是说，你放一张图进去，它接到的任务是「**把这张图画成别的东西**」，不是「照着这张图的风格另画一个人」。于是必然出你说的那两件事：

- **带上了背景** —— 图生图会继承原图的构图和环境，提示词里写 `solid pure white background` 也盖不掉；
- **直接改写了你给的那张** —— 因为它的任务本来就是改那张，不是新画。

所以正确做法是**纯文生图**（参考图留空）：风格靠提示词那串技术词（`hard pixel edges, no anti-aliasing, no dithering`）扛，**调色板统一由我在后期做**——把六张的像素映射到主角那套 16 色上，这一步是确定性的，比让模型自己对齐靠谱得多。

留着备用的方格图（`assets/npc_raw/_ref/` 下那几张）只是给你我看的参照物，**不要传给模型**：

| 文件 | 用途 |
|---|---|
| `assets/npc_raw/_ref/hero_side_512.png` | 我后期做调色板映射时的对照基准 |
| `assets/npc_raw/_ref/hero_front_512.png` | 同上，正面 |
| `assets/npc_raw/_ref/hero_frames_preview.png` | 36 帧总览，我自己看 |

> 参考图张数上限是 3（`supports 0~3 image content item(s)`），但**上限是 3 不代表要用满**，对这条需求正解是 0。

唯一可能需要传图的场景：六张出完、发现有人的**轮廓**崩了，拿一张已成功的 NPC 去做图生图微调。那是补救手段，不是常规流程。

## 2.6 判定标准：**别在 2048 上评，在 32×32 上评**

第一版出图（`qwen-image-3.0-distill`，纯文生图）的实测结论，写在这里免得再走一遍：

**内容全部正确**——灰头巾、蓝棉袄、补丁、布鞋、手交叠、白头发的瘦老太太，一个不差。说明模型读得懂英文提示词，**语言不是问题**。

**但比例是错的**：它出的是写实七头身，我们游戏是**三头身的 chibi**（主角就是大脑袋小身子）。把两张图都缩到最终尺寸 32×32 一比，差距是致命的：

| 图 | 缩到 32×32 后 |
|---|---|
| 主角（我们的基准） | 大头、脸、深色外套、腿，一眼认得出 |
| AI 第一版（蹲着那张） | 一团，认不出是什么 |
| AI 第一版（站着那张） | 「一个穿深蓝衣服的瘦子」，没有年龄没有身份 |

结论：**像素风没写对不是主因，比例没写对才是。** 写实比例的东西缩到 32px 必然变成牙签——1/7 的头在 32px 里只有 4~5 个像素，五官全没了。

所以六段提示词的前缀已经在 2026-11-27 15:2x 改过，加了硬约束：

```
SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height,
three heads tall, short stubby limbs, flat cel-shaded color blocks with at most
3 tones per material ... no soft shading, no gradient
```

`chibi` / `super-deformed` 是模型认得的通用词，配上「头占身高三分之一」「三头身」这种可量化的描述，比单说 `pixel art` 有效得多。

**验收流程（我这边）**：你给 2048 大图 → 我裁白底、等比缩成 32×32、量化到 16 色 → 贴进游戏和主角并排看。**我只看 32×32 那一版**，大图好不好看我不评。

---

一段就是一个完整提示词，复制、粘贴、出图。**六段之间只改「—」后面的人设部分，前面那串一个字都不要动。**

### 3.1 W1 · 农妇甲（1926 / 1951 / 1976 三帧，同一人变老，共用这一张）

```
chibi pixel art sprite, 16-bit era chinese rural village, muted earthy palette with muted blue and grey, limited color palette, SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height, three heads tall, short stubby limbs, flat cel-shaded color blocks with at most 3 tones per material, hard pixel edges, no anti-aliasing, no dithering gradients, no soft shading, no gradient, full body standing figure, three-quarter side view facing left, centered, full figure head to toe, solid pure white background, no text, no border, no ground shadow, single person only — an elderly chinese peasant woman in her fifties, dark blue cotton jacket with faded patches, grey cloth headscarf tied at the back, wide cloth trousers, cloth shoes, hands clasped in front of her waist, slightly hunched back, weathered calm face, thin lips
```

### 3.2 W2 · 农妇乙（1926 / 1951 / 1976 三帧）

```
chibi pixel art sprite, 16-bit era chinese rural village, muted earthy palette with muted blue and grey, limited color palette, SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height, three heads tall, short stubby limbs, flat cel-shaded color blocks with at most 3 tones per material, hard pixel edges, no anti-aliasing, no dithering gradients, no soft shading, no gradient, full body standing figure, three-quarter side view facing left, centered, full figure head to toe, solid pure white background, no text, no border, no ground shadow, single person only — a middle-aged chinese peasant woman in her forties, indigo blue jacket, sleeves rolled up, hair in a low bun with a wooden hairpin, apron tied at the waist, cloth shoes, one hand resting on her hip, upright posture, sun-darkened face, plain expression
```

### 3.3 M1 · 男声甲（1951 田边 / 2001 两帧）

```
chibi pixel art sprite, 16-bit era chinese rural village, muted earthy palette with muted blue and grey, limited color palette, SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height, three heads tall, short stubby limbs, flat cel-shaded color blocks with at most 3 tones per material, hard pixel edges, no anti-aliasing, no dithering gradients, no soft shading, no gradient, full body standing figure, three-quarter side view facing left, centered, full figure head to toe, solid pure white background, no text, no border, no ground shadow, single person only — an elderly chinese farmer in his sixties, dark grey padded cotton jacket, cloth belt at waist, short cropped grey hair, deep wrinkles, holding a bamboo pipe in one hand, slightly bowed shoulders, worn cloth shoes, calm tired face
```

### 3.4 M2 · 男声乙（1951 田边 / 2001 两帧）

```
chibi pixel art sprite, 16-bit era chinese rural village, muted earthy palette with muted blue and grey, limited color palette, SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height, three heads tall, short stubby limbs, flat cel-shaded color blocks with at most 3 tones per material, hard pixel edges, no anti-aliasing, no dithering gradients, no soft shading, no gradient, full body standing figure, three-quarter side view facing left, centered, full figure head to toe, solid pure white background, no text, no border, no ground shadow, single person only — a middle-aged chinese farmer in his forties, faded blue work jacket, cotton trousers rolled to ankle, straw hat pushed back on his head, bare forearms, straw sandals, standing straight with arms at sides, sunburnt square face, blunt expression
```

### 3.5 W3 · 2026 老太太

```
chibi pixel art sprite, 16-bit era chinese rural village, muted earthy palette with muted blue and grey, limited color palette, SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height, three heads tall, short stubby limbs, flat cel-shaded color blocks with at most 3 tones per material, hard pixel edges, no anti-aliasing, no dithering gradients, no soft shading, no gradient, full body standing figure, three-quarter side view facing left, centered, full figure head to toe, solid pure white background, no text, no border, no ground shadow, single person only — an elderly chinese woman in her seventies in 2026, plain modern dark grey cardigan over a cotton shirt, short permed grey hair, reading glasses on a cord around her neck, dark trousers, soft walking shoes, both hands on a simple wooden walking stick, upright but frail posture, gentle lined face
```

### 3.6 M3 · 2026 年轻居民

```
chibi pixel art sprite, 16-bit era chinese rural village, muted earthy palette with muted blue and grey, limited color palette, SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height, three heads tall, short stubby limbs, flat cel-shaded color blocks with at most 3 tones per material, hard pixel edges, no anti-aliasing, no dithering gradients, no soft shading, no gradient, full body standing figure, three-quarter side view facing left, centered, full figure head to toe, solid pure white background, no text, no border, no ground shadow, single person only — a young man in his late twenties in 2026, dark navy casual jacket over a light t-shirt, straight-leg dark jeans, white sneakers, short modern haircut, thin black-framed glasses, phone in one hand at his side, relaxed stance, neutral calm face
```

> **v1 → v3 改过的一处事实错误**：旧卡把 M1/M2 写成「1926/1951/1976」，错了。按 `docs/配音台词卡-豆包.md:163,205,247`，M1/M2 说话的场景是 `a2_field`（1951 田边）、`a4_site`、`a4_field`（2001）。人设句本身不用改（六十岁农民在 1951 和 2001 都成立），只是帧归属要对。
>
> **v3 的两处补漏**：①原来把提示词拆成「前缀 + 人设句」两截让你自己拼，是我图排版整齐，实际用起来就是要你自己拼——现在六段各自完整可直接粘。②补了 §2.5 的参考图用法（原先整段漏了）。

---

## 4. 第一步：只跑 W1 一张，然后自检

跑完先别急着出剩下五张，**用眼睛过一遍这 6 条**：

- [ ] 背景是**干净纯白**，没有灰底、没有渐变、没有场景
- [ ] **脚没被裁**，头顶到脚底都在画面里
- [ ] 画面里**只有一个人**，没有文字、没有边框、没有水印
- [ ] **侧身朝左**（不是正面、不是朝右）
- [ ] 一身衣服能看出是**1926 年代的中国农村妇女**（深蓝布袄 + 灰头巾）
- [ ] **把这张图缩到指甲盖那么小（32×32 大小）看一眼，还认得出是个戴头巾的老太太吗**

最后一条最狠，也最重要。认不出就说明问题在提示词不在尺寸——32×32 就是终点，没有更大的余地了。

**判完之后**：存成 `assets/npc_raw/w1.png`，跟我说一声。**我把这张后处理成 32×32 贴进游戏给你看效果**，确认「进游戏还认得出」再放开后五张。这样最坏情况只废一张。

---

## 5. 第二步：剩下五张

第一张确认可用后，按 **W2 → M1 → M2 → W3 → M3** 的顺序出。每张只换 §3 里对应的那一整段，尺寸、seed、负面词、参考图全部不动。

每个都过一遍 §4 的 6 条自检。

---

## 6. 存哪、叫什么

```
shift/assets/npc_raw/
    w1.png
    w2.png
    m1.png
    m2.png
    w3.png
    m3.png
```

- 目录 `assets/npc_raw/` **已加进 `.gitignore`**，原图不入库，你直接丢进去就行，不用 git add。
- **文件名必须就是 `<id>.png`**（`w1.png` 这种），不要 `w1_farmer_wife_a.png`。游戏里读的是 `res://assets/npc/<id>.png`，我后处理时按同名换出去，文件名对不上就得手工改。
- 有试跑失败的废图，直接覆盖掉或者删掉，别留一堆 `w1-2.png`。

---

## 7. 出问题时对照这张表改

| 症状 | 原因 | 改法 |
|---|---|---|
| 半写实/糊/有渐变 | **提示词智能改写开着** | 关掉重跑。这是 90% 的「风格崩了」 |
| 像素点是抖的、边缘有杂色 | 模型在画「pixel-art 观感」而不是硬边 | 负面词加 `dithering`；仍不行就换 `qwen-image-3.0` |
| 背景不是纯白 | 模型自己加了地面/墙面 | 负面词加 `background scenery`；前缀 `solid pure white background` 保持不动 |
| 白底但有灰色投影 | 默认打光 | 负面词 `ground shadow`，必要时加 `no shadow` |
| 人太小、四周大片白 | 构图问题 | 前缀补 `the figure fills most of the frame vertically` |
| 出现两个人 | 模型脑补 | 负面词 `multiple people, crowd`，重跑 |
| 脚被裁 | 构图太满 | 前缀补 `full figure with margin above head and below feet` |
| **六张像六个人画的** | 前缀被改了 / 换了模型 / seed 变了 | 前缀逐字比对、模型固定在同一个、seed 固定 |
| **六张比例不一致**（有的三头身有的七头身） | 模型没吃到 chibi 那句 | 前缀里 `SUPER-DEFORMED CHIBI PROPORTIONS` 一个字都别删；重跑 |
| **人是写实比例/大长腿** | 模型按通用插画先验走 | 前缀里的「head about one third of total body height, three heads tall」是硬约束，别删；负面词加 `realistic proportions, tall slender figure, seven heads tall` |
| 出图带平台水印 | 平台默认 | 控制台找「去水印/专业版」选项。百炼直出一般无水印，有就是入口选错了 |

---

## 8. 我验收什么（你不用管，但知道标准不吃亏）

- [ ] 6 张齐，同一个模型、同一个 seed 出的
- [ ] 白底干净，抠完没有白边毛刺
- [ ] **缩到 32×32 后六个人互相认得出**（这条翻车就说明这条路走不通，得换 §10 的路子）
- [ ] 六人身高比例接近（不能四个人一米七、两个人一米五）
- [ ] 没有文字/边框/第二个人/水印

---

## 9. 不要做的事

- 不要改六段提示词的开头那串（6 张必须共用；改了就不成套，风格立刻散）
- 不要一次出 6 张（第一张不对就是六张废）
- 不要开提示词改写（见 §7 第一行）
- 不要自己缩图、不要自己抠背景（我这边有脚本，你做反而会引入白边和糊边）
- 不要动 `assets/npc/`（那是最终成品目录，由我写）
- 不要把图丢进 `assets/audio_raw/`（那是音频目录）

---

## 10. 另一条路（我建议**并行做**，不是让你选）

上面这六张出完是 6 次调用 + 我 6 次后处理。还有一条零成本的路，我这边 30 分钟能出结果：

**拿 `美术资产/主角/Sprite-主角-Sheet.png` 改**——主角本身就是 32×32 的像素小人，是这条片子的"正统画风"。换调色板 + 改轮廓（头巾/草帽/拐杖/眼镜/体态），做六个人。

两条路的真实差别：

| | AI 出图（§3） | 主角 sheet 改（§10） |
|---|---|---|
| 风格和主角一致 | 靠提示词逼近，**做不到 100%** | **100%**（同一套像素语言） |
| 六人辨识度 | 模型自由发挥，可能脸都差不多 | 靠我手工拉开轮廓，可控 |
| 成本 | 6 次调用 + 6 次抠图/降采样 | 0 元，30 分钟 |
| 上限 | 大图好看，缩到 32×32 是**降维损失** | 一开始就在 32×32，无损失 |
| 风险 | 水印/风格崩/六张不齐 | 可能"太像主角"、变化不够大胆 |

所以我的建议：**你先跑 W1（一张就够），我同时做 §10 的版本**。两边都出 32×32 贴进游戏截图对比，谁的辨识度好就用谁，输的那条直接丢，不纠缠。W1 那一次调用的钱不会白花——它同时验证了「AI 这条路在 32×32 上到底行不行」。