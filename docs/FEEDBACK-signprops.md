# 路标与坝贴图化 — 交付记录（P1）

> 会话 `p1-signprops` 在提交前异常终止（无收尾消息），代码与素材已落盘。
> lead 接手做了复验、补写本文件并无误提交。**结果可用，过程不完整。**

## 做了什么

| 对象 | 之前 | 现在 |
|---|---|---|
| 「路标」×4（a4/a5 各 4 个） | `_prop_tex()` 不认这个 label ⇒ 退回纯色块 | 4 张 `32×64` 木牌贴图 `sign_a..d.png`，按 shape 下标轮换 |
| 「坝」（五帧各 1 个，`rect` 8×4 格） | 整张 `dam.png`（水+石排+水）拉伸，坝一长石头就变形 | `dam_wall.png` `32×64` 石砌瓦**世界坐标平铺**（8×2 整瓦，不切边不缩放） |

## 实现要点

- `scripts/asset_draw.gd`：`SIGN_TEXS[4]` + `sign_tex(idx)`、`DAM_TEX` + `dam_tex()`。
- `scripts/world_view.gd`：
  - `_collect_front()` 给 `prop` 条目带上 `si`（shape 下标），`_draw_prop()` 新增 `si` 参数。
  - 路标按 `si` 轮换，**不用坐标哈希**：4 个路标的 x/y 都被 4 整除，`x % 4` 之类会全撞同一张牌。
  - 路标 **1:1 原尺寸**落位（底边对齐 shape 底边、水平居中），牌高一人（主角一帧也是 32×64）。
  - 坝：`draw_texture_rect(..., true, ...)` 平铺；拿不到新瓦时退回旧的整张 `dam.png`（`asset_draw_check` 断言它必须存在）。

## 复验（lead 亲跑）

- `asset_draw_check fails=0`、`scene_bake_check fails=0 checks=3130`、`sort_check fails=0`、`npc_check fails=0`、`phasing_check fails=0 warns=0`。
- `greybox`：`REACH_OK=true`、`UNEXPLAINED_BLOCKS=0`、`blocked_at_step=[145,155,793,395]`（不变）、`standable=10085`、`to_a5=8597`、`band 240/240`。
- 游戏实机截图：`lab/_shots/shot_sign_a5.png`（路标）、`lab/_shots/shot_dam_a5.png`（坝）、`lab/_shots/shot_sign_a4.png`。

## 我自认的问题

1. 路标牌面偏小（32 宽里牌面只占约 20px），远看更像"一根杆子挑着块小木头"，不如星露谷那种大木牌醒目。
2. 坝现在读成"石砌矮墙/平台边缘"，不像拦水坝——因为水面交给了底下的河 polygon，坝本身没有高差。
3. 路标标签「路标」两个字画在牌子右侧，牌面本身没有字（要做"回村·SHIFT"那种字牌需要另做 32×64 带字贴图，本轮没做）。