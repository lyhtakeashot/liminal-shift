# N1 · NPC 立绘生成执行文档（百炼控制台，6 张）

> lead 出卡 2026-11-27 14:50（**v2，取代 v1 全部内容**）· 对应 `docs/剩余工作流程表.md` 的 N1
> 执行人：用户（自己走百炼控制台）　产出：`assets/npc_raw/` 里 6 张原图
> 总时长：第一张 10 分钟（含调参），剩下 5 张 20 分钟。

---

## 0. 为什么只出 6 张、且只出「站着的人」

游戏里 NPC 只有 **1 格见方（32×32 像素，和主角同尺寸）**，就是站在村里的一个人影。不需要动作、不需要表情、不需要 4 方向——朝向靠代码水平翻转。

**你出大图，我缩。** 直接让模型出 32×32 只会得到一团糊。所以这条路是：1024×1024 出图 → 我抠背景 → 再降到 32×32 → 限色 16 色。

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

3. **看一眼剩余额度**。控制台会显示免费额度/计费方式，先确认够跑 6~10 次（第一张可能要试 2~3 次）。

---

## 2. 参数（照填，别改）

| 项 | 值 |
|---|---|
| 尺寸 | **1024 × 1024**（方图。成品缩成 1 格见方，方图才能整张等比缩、不用裁） |
| 张数 | **1 张 / 次**。不要一次要 4 张，第一张不对就是四张废 |
| 背景 | 纯白 `#FFFFFF`（提示词里已写死，抠图靠这个） |
| 姿态 | 站立全身，**侧身 3/4 朝左**（向右靠代码翻转） |
| **提示词智能改写 / prompt 扩写** | **必须关掉**。这是最容易踩的坑——开着的话它会把「pixel art」改写成「高清写实」，出来全是糊的半写实，风格直接崩 |
| 负面提示词（有就填） | `blurry, photorealistic, anti-aliased, gradient, dithering, text, watermark, border, ground shadow, multiple people, cropped, background scenery, low contrast` |
| seed（有就填） | 填一个固定值（比如 `42`）并记下来，6 张尽量用同一个 seed，风格更稳 |

---

## 3. 六段提示词（§3.1 前缀 + §3.2 人设句，拼起来整段粘）

**前缀一字不改**，6 张都用同一段。只换后面的人设句。

### 3.1 统一前缀

```
pixel art, 16-bit era, chinese rural village, muted earthy palette with muted blue and grey, limited color palette, hard pixel edges, no anti-aliasing, no dithering gradients, full body standing character, three-quarter side view facing left, simple flat colors, clear silhouette, no outline glow, no text, no border, no ground shadow, solid pure white background, centered, full figure head to toe, square composition,
```

### 3.2 六个人设句

**W1 · 农妇甲**（1926 / 1951 / 1976 三帧，同一人变老，共用这一张）

```
an elderly chinese peasant woman in her fifties, dark blue cotton jacket with faded patches, grey cloth headscarf tied at the back, wide cloth trousers, cloth shoes, hands clasped in front of her waist, slightly hunched back, weathered calm face, thin lips
```

**W2 · 农妇乙**（1926 / 1951 / 1976 三帧）

```
a middle-aged chinese peasant woman in her forties, indigo blue jacket, sleeves rolled up, hair in a low bun with a wooden hairpin, apron tied at the waist, cloth shoes, one hand resting on her hip, upright posture, sun-darkened face, plain expression
```

**M1 · 男声甲**（1951 田边 / 2001 两帧）

```
an elderly chinese farmer in his sixties, dark grey padded cotton jacket, cloth belt at waist, short cropped grey hair, deep wrinkles, holding a bamboo pipe in one hand, slightly bowed shoulders, worn cloth shoes, calm tired face
```

**M2 · 男声乙**（1951 田边 / 2001 两帧）

```
a middle-aged chinese farmer in his forties, faded blue work jacket, cotton trousers rolled to ankle, straw hat pushed back on his head, bare forearms, straw sandals, standing straight with arms at sides, sunburnt square face, blunt expression
```

**W3 · 2026 老太太**

```
an elderly chinese woman in her seventies in 2026, plain modern dark grey cardigan over a cotton shirt, short permed grey hair, reading glasses on a cord around her neck, dark trousers, soft walking shoes, both hands on a simple wooden walking stick, upright but frail posture, gentle lined face
```

**M3 · 2026 年轻居民**

```
a young chinese man in his late twenties in 2026, dark navy casual jacket over a light t-shirt, straight-leg dark jeans, white sneakers, short modern haircut, thin black-framed glasses, phone in one hand at his side, relaxed stance, neutral calm face
```

> **v1 → v2 的一处改错**：旧卡把 M1/M2 写成「1926/1951/1976」，错了。按 `docs/配音台词卡-豆包.md:163,205,247`，M1/M2 说话的场景是 `a2_field`（1951 田边）、`a4_site`、`a4_field`（2001）。人设句不用改（六十岁农民在 1951 和 2001 都成立），只是帧归属要对。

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

第一张确认可用后，按 **W2 → M1 → M2 → W3 → M3** 的顺序出。每张只改 §3.2 的人设句，前缀、尺寸、seed、负面词全部不动。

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
| 像素点是抖的、边缘有杂色 | 模型在画「pixel-art 观感」而不是硬边 | 前缀里 `no dithering gradients` 已在，再补负面词 `dithering`；仍不行就换 `qwen-image-3.0` |
| 背景不是纯白 | 模型自己加了地面/墙面 | 负面词加 `background scenery`；前缀 `solid pure white background` 保持不动 |
| 白底但有灰色投影 | 默认打光 | 负面词 `ground shadow`，必要时加 `no shadow` |
| 人太小、四周大片白 | 构图问题 | 前缀补 `the figure fills most of the frame vertically` |
| 出现两个人 | 模型脑补 | 负面词 `multiple people, crowd`，重跑 |
| 脚被裁 | 构图太满 | 前缀补 `full figure with margin above head and below feet` |
| 六张像六个画师 | 前缀被改了 / 换了模型 / seed 变了 | 前缀逐字比对、模型固定在同一个、seed 固定 |
| 出图带平台水印 | 平台默认 | 控制台找「去水印/专业版」选项；百炼直出的图一般无水印，若有就是选错了入口 |

---

## 8. 我验收什么（你不用管，但知道标准不吃亏）

- [ ] 6 张齐，同一个模型出的
- [ ] 白底干净，抠完没有白边毛刺
- [ ] **缩到 32×32 后六个人互相认得出**（这条翻车就说明这条路走不通，得改本地画）
- [ ] 六人身高比例接近（不能四个人一米七、两个人一米五）
- [ ] 没有文字/边框/第二个人/水印

**如果 32×32 之后糊成一团**：不是你的操作问题，是这条路的上限。到那一步就换方案——用 `scripts/asset_draw.gd` 的现有画法手写 32×32，或者拿主角 sheet 的配色改。我会直接说换，不会让你反复重跑。

---

## 9. 不要做的事

- 不要改提示词前缀（6 张必须共用；改了就不成套，风格立刻散）
- 不要一次出 6 张（第一张不对就是六张废）
- 不要开提示词改写（见 §7 第一行）
- 不要自己缩图、不要自己抠背景（我这边有脚本，你做反而会引入白边和糊边）
- 不要动 `assets/npc/`（那是最终成品目录，由我写）
- 出图**不要**放 `assets/audio_raw/`（那是音频）