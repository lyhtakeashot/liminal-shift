# FEEDBACK 老槐换皮：图像模型生成 + 像素级收敛（tree_a1..a3）· 2026-12-01

用户口径：「树的美术做的太差了，需要重新做，用图像生成类的模型，这样的美术水平会高一点。」

只动三张 PNG + 一个 lab 脚本：`scripts/**`、`data/**`、`scenes/**` **一个字没碰**。

## 1. 旧树为什么差

- **形状是程序画的靶盘**：树冠 = 三层同心圆 + 两条刷子弧 + 十几个散点，192px 下放大 4 倍像
  一个绿色雷达图，不像树（对照图下半行左）。
- **自带椭圆地面阴影**：贴图最下沿一条宽行是程序画的椭圆 shadow，落在石板上是块灰饼。
- **三张不是同一棵树**：a1/a2 是圆形色块、a3 才是靶盘形，年代推进反而「树变样」。
- 只有 14 色，且树冠的深绿描边色与树皮色区隔全靠面积，缩小后糊成一坨。

## 2. 生图（本机权益额度，不扣积分）

```
node "D:\Documents\deepseek-harness\default-workspace\qwen-media.mjs" image "<prompt>" --size "1024*1024" --out lab\_tree_src_1.png
```

**选用的提示词（v1）**：

```
Pixel art game sprite of ONE single mature Chinese pagoda tree (huai tree), front view,
whole tree fully inside the frame with a clear margin: thick dark brown gnarled trunk that
splits into two strong branches, wide layered lumpy rounded canopy made of 3-4 flat clumps
of muted olive-green foliage, a few individual leaf pixels breaking the silhouette edge,
earthy desaturated palette (olive green, sage green, warm grey-brown bark), 16-bit RPG asset
style, flat shading with two tones per material, crisp pixel grid, no anti-aliasing, no
dithering gradients, hard pixel edges, limited color palette of 14 colors, centered on pure
white background, no ground shadow, no ground, no grass, no other objects, no text, no
border, no frame
```

要点：**必须显式写 `no anti-aliasing, no dithering gradients, hard pixel edges`**——只写
`pixel art` 会被理解成「加马赛克滤镜」，出来仍是平滑插值再缩。

备选 v2（`lab/_tree_src_2.png`，未采用）把树冠改成 `broad dense ROUND dome-shaped crown
(not umbrella shaped, not flat-topped)`；更槐，但高频碎块缩到 64px 就成马赛克噪点，弃。
结论：**大色块 + 少结构**在 64px 才站得住，所以选 v1。

## 3. 后处理管线 `lab/_tree_ai.py`

```
python lab\_tree_ai.py lab\_tree_src_1.png            # 只打印指标 + 出 4× 预览
python lab\_tree_ai.py lab\_tree_src_1.png --write    # 真正写三张 PNG
python lab\_tree_ai.py --cmp                        # 出 lab/_shots/tree_cmp.png
```

| 步 | 做法 | 参数 |
| --- | --- | --- |
| 抠底 | 四边 flood-fill 近白（Chebyshev ≤ 22） | `BG_TOL=22` |
| 补洞 | `fg &= ~near` 抠掉被树冠围住的「天空洞」 | — |
| 去光晕 | 腐蚀 1px（源图抗锯齿会在轮廓留一圈浅色，不腐蚀就有白边） | — |
| 缩放 | 取 bbox → 等比塞进 64/128/192，**底边留在 size−2** | `FILL_W=0.74 FILL_H=0.80` |
| 限色 | 按 `r>=g+6 & r>=b+10` 分树干 / 树冠，**两组各自量化** | `N_BARK=6 N_LEAF=9` |
| 压暗 | 乘 `TARGET_LUM/均值亮度` 对到世界瓦片均值 `#6E6A58` 附近 | `TARGET_LUM=88` |
| 描边 | alpha 轮廓外扩 1px，纯色 `(26,23,20)` | `OUTLINE` |

四个坑（都踩过）：

1. `px[m][bark] = …` 是 chained index，写的是 numpy 副本，**必须整块回写** `sel=px[m]; sel[…]=…; px[m]=sel`。
2. `Image.fromarray(int16 数组)` 报 `Cannot handle this data type: (1, 1, 3), '<i2'`——先 `astype(np.uint8)` 再 quantize。
3. 只做四边 flood-fill 会把**树枝之间围起来的白色空隙**留下（树心一块死白）。
4. 不腐蚀 1px，缩到 64px 时轮廓会有一圈「半透明浅边」，描边盖不住。

## 4. 交付的三张图

| 文件 | 边长 | 不透明像素 | 色数 | bbox | 树干 / 树冠像素 |
| --- | --- | --- | --- | --- | --- |
| `tree_a1.png` | 64 | 1367 | 16 | (7,12)–(56,63) | 332 / 1035 |
| `tree_a2.png` | 128 | 5043 | 16 | (15,25)–(112,127) | 1261 / 3782 |
| `tree_a3.png` | 192 | 10774 | 16 | (24,40)–(168,191) | 2739 / 8035 |

四角全 `(0,0,0,0)`；**底边贴到最后一像素行**（和动画里「脚线 = 圆心 + 半径」对上，不悬空）。
树干与树冠分属两套调色板（6 + 9 + 1 描边 = 16），**绝不会并成一色**。

## 5. 为什么一行代码都不用改

- `world_view.gd:1393` `_prop_box()`：贴图按「高度 = 2×半径、宽度 = 高度×宽高比、底边对齐圆心+半径」画，
  所以图片只要**边长 = 2×radius 的方图**就 1:1 上屏（a1 64 / a2 128 / a3–a5 192）。
- 三张都保持原来的边长、四角透明、内容占满画布（1024 方图等比塞满），所以**不需要改 `asset_draw.gd` 的映射**。
- 排序键 `_circle_sort_y()`（`world_view.gd:920`）取 `center.y + rad`，与贴图像素无关 ⇒ 换图不动 y-sort。

## 6. 验收

| 检查 | 结果 |
| --- | --- |
| `_mdtest/house_art_check.gd` | `checks=99 fails=0` |
| `_mdtest/asset_draw_check.gd` | `fails=0` |
| `_mdtest/sort_check.gd` | `fails=0` |
| `_mdtest/greybox_check.gd` | `standable=9665 to_a5=8243 blocked_at_step=[145,118,768,391] band 240/240` |

重导入姿势（`--import` 本身不重扫改动过的 PNG）：往同目录放一个临时 png → `--import` →
删掉 → 再 `--import` 一次。

## 7. 实机

- `lab/_shots/tree_new_a5.png`：A5 十字路口，192px 老槐立在石板广场正中，两个 NPC 分立左右，
  树冠压着石板、树干双杈分叉清楚；右下角玩具铺的院墙/邮筒/信箱同框，色调与房子、路面同族。
- `lab/_shots/tree_new_a1.png`：A1 坝下草地，64px 小树 + 玩家并排，轮廓与草地纹理不打架；
  画面上方是鲁家的院墙与门。
- `lab/_shots/tree_cmp.png`：同一机位 4× 对照，上行 64px、下行 192px，左旧右新。

## 8. 遗留 / 下一手

- **A1 那张的房子只露了下半截**：树在 y1632–1696，鲁家院墙在 y768–1120，纵向跨 896px > 720 视口，
  而且 `camera_rig._clamp()` 有 `c.y ≥ target_pos.y + FOOT_Y − SAFE_BOTTOM`（人贴下沿时镜头不许再往上）
  ——想把房子整个收进画面就得把人挪到 y≈1100 的院子里，那时树就出画了。要么接受半截，要么后续给 A1
  换个更近的房子位。
- **树没有投影**：源图明确要求无地面阴影（否则石板/草地各需要一套）。若用户觉得「发飘」，下一步用
  代码补一个椭圆 alpha 渐变，而不是让模型画。
- **A2（128px）没有单独实拍**：a2 与 a3 共用同一棵树的等比版本，`_tree_prev.png` 里三档并排看过。
- 备选源图 `lab/_tree_src_2.png` 保留在 lab，未采用。