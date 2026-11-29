# 任务书：小地图做成真的（M-MINI）

> 签发：lead（2026-11-29 15:35）· 优先级：P1（用户点名要求）
> 现状证据：`scripts/hud.gd:142-147` 的 `_draw_minimap()` 只画了三样东西——一个 200×150 的深色底框、一圈边线、一个黄点。
> `scripts/hud.gd:139-140` 的注释写着「不画 houses/roads/地标（HUD 不读 frames.json）」，这不是设计决定，是当初的偷懒。
> 用户 2026-11-29：「小地图这一点一直没有实现，我不知道你故意没做，还是一直在忽略」。**结论：按「没做」处理，现在补。**

## 1 目标

HUD 右上角那块 200×150 的方块，从「空框 + 黄点」变成**真的小地图**：能看到河、路、房子、田、地标的缩略图，加上玩家位置和一个朝向标记。

不做的事（明确排除）：
- 不做地图册/大地图全屏界面（另议，不占本任务时间）
- 不做迷雾/未探索遮罩（会毁掉「一眼看到全貌」的导航价值）
- 不做实时重绘：**小地图是烘焙好的静态图**，切帧换图，玩家点实时画

## 2 方案（唯一方案，别自己发挥）

### 2.1 烘焙五张缩略图（离线，python）

脚本 `lab/_mk_minimap.py`，读 **`git show HEAD:data/frames.json`**（不要读工作区文件——`door-fix` 正在改它）+ `_ref/houses/houses_data.json`（只读）。

输出 `assets/ui/minimap_a1_1926.png` … `minimap_a5_2026.png`，**每张 400×300**（HUD 显示时按 2:1 缩到 200×150，Retina 友好；用 `Image.SCALE_NEAREST` 直接 440×330 → 400×300 也行，自己保证 400×300 整）。

世界是 **4800×3600 → 400×300 正好 12:1**，一格 32px → 图上 2.67px，所以：

| 图元 | 画法 |
|---|---|
| 底 | `#3a352c`（土色） |
| 水（`water` polygon） | `#38506b` |
| 路（label 含「路」的 polygon、`road` rect） | `#6d6350`，宽 3px |
| 房屋（`_ref/houses/houses_data.json` 每条 `lot`/`wings`） | `#241f1a` 实心 + `#0f0d0b` 1px 边；当前帧不存在的房子不画 |
| 田（`label` 含「田」的 polygon） | `#5d5b3b` |
| 山体（`label` 含「山」的 polygon） | `#4a453c` |
| 地标（井/坝/老槐/超市/学校，坐标从 `data/frames.json` 的 hotspots 里按 title 关键词取） | 2×2 的 `#c9a45c` 点 |

帧内元素按 `frames.json` 的真实字段画，**别自己发明图层**。不确定某个字段的含义时，先 `grep` 现成代码里谁在读它（`scripts/frame_data.gd`、`scripts/world_view.gd`）。

### 2.2 HUD 接线（`scripts/hud.gd`，只改小地图相关部分）

- 新增 `const MINIMAP_TEX := { "a1_1926": preload(...), ... }`（5 条，`preload` 静态引用，导出时才会被打进 pck）
- `_draw_minimap()` 改为：
  1. `draw_texture_rect_region(MINIMAP_TEX[frame_id], r, Rect2(Vector2.ZERO, MINIMAP_TEX[frame_id].get_size()), Color(1,1,1, bg_a + 0.25))` —— 底板透明度沿用现有 `0.45 / 0.62` 的意图，但**图本身要不透明**，只降 alpha 到 0.88（时间轴模式 0.72），别把地图洗成灰雾
  2. 外框 1px `#8c7b5e`
  3. 玩家：`draw_circle(minimap_point(player_pos), 3.0 * UI, Color(0.95,0.85,0.60))` + **一个 4px 的朝向短线**（用玩家朝向或 `walk_phase` 推不出方向就用最后移动向量，`main.gd` 里有 `player_face`/`facing` 这类字段就复用；没有就画圆点即可，别为此改其它脚本）
  4. 小地图左上角一行 9px 字：`1926`（年份），颜色 `#d8cfae`
- **不要动** `minimap_rect()` / `minimap_point()` 的几何（`_mdtest/hud_check.gd` 依赖它们）

### 2.3 门禁 `_mdtest/minimap_check.gd`（新建）

- G1：五张图都存在、尺寸都是 400×300、非空（alpha 覆盖 > 60%）
- G2：每个 `frame_id` 都能在 `MINIMAP_TEX` 里查到
- G3：`minimap_point(Vector2(0,0))` 落在 `minimap_rect()` 内，`minimap_point(world_size)` 也落在框内（不越界）
- G4：五张图两两不相同（md5 差 ≥ 4 组不同 ⇒ 5 张全不同），防「五帧画成一张」
- G5：烘焙脚本重跑一次结果幂等（同输入 ⇒ 同 md5），防不确定输出

## 3 白名单（只许动这些）

- 新建：`lab/_mk_minimap.py`、`assets/ui/minimap_a1_1926.png` … `minimap_a5_2026.png`（5 张）、`_mdtest/minimap_check.gd`
- 改：`scripts/hud.gd`（**只许改小地图相关：常量表 + `_draw_minimap()`**，其它函数一行不碰）
- 新建反馈：`docs/FEEDBACK-minimap-exec.md`

**禁碰**：`data/frames.json`（door-fix 在写，你只读 `git show HEAD:`）、`scripts/timeline.gd`、`scripts/main.gd`、`scripts/world_view.gd`、`scripts/camera_rig.gd`、`scripts/player.gd`、任何 `_mdtest/` 里的既有文件。

## 4 回归（交付前必须自己跑完，把输出贴进反馈）

```
cmd /c "\"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/hud_check.gd > lab\_out_hud.txt 2>&1"
```
以及 `minimap_check.gd`、`scene_bake_check.gd`、`greybox_check.gd`、`phasing_check.gd`、`sort_check.gd`、`npc_check.gd`、`asset_draw_check.gd`。

基线必须逐位不变：`solids=238/299/379/649/834`、`hotspots=10/11/13/12/8`、`standable=9665`、`to_a5=8177`、`blocked_at_step=[145,155,793,395]`。（注意：`furn-solid` 之后 standable 已降到各帧 9529/…/7947，**以你实际跑出来的 HEAD 值为准**，变化必须是 0，不是绝对值。）

## 5 交付

- commit 分两次：`art(minimap): bake five frame thumbnails` + `feat(hud): draw real minimap`
- 反馈文件写：五张图的实际 md5、G1–G5 输出、回归输出、你看图后的自我评价（哪些图元看不清）
- 不许 push
---

## 6 追加（2026-11-29 15:36，用户点名要求）

**M 键切换全屏大地图。** 本条与 §1–§5 同等约束力，做完小地图必须接着做这条。

### 6.1 烘焙多一张大图

`lab/_mk_minimap.py` 增加第二种输出：`assets/ui/mapbig_a1_1926.png` … `mapbig_a5_2026.png`，**1200×900**（世界 4800×3600 → 4:1，整除）。

- 与 400×300 用**同一套矢量绘制代码**，只把缩放系数与线宽参数化（400 版线宽 1px、1200 版线宽 2px），**不要**拿 400×300 放大 3 倍糊出来。
- 1200×900 版可以多画一档细节：房屋名（`_ref/houses/houses_data.json` 里的 `name`，9px 字，压在房屋矩形下沿）、地标名（老井/坝/老槐/超市/学校），**只在 1200 版画**。

### 6.2 大地图浮层（新建 `scripts/map_view.gd`）

仿 `scripts/diary_view.gd` 的既有做法（它是同类浮层：CanvasLayer、`open()/close()/is_open()`、`process_mode = PROCESS_MODE_ALWAYS`）：

- `M` 键开/关；`ESC` 也关；打开时**世界停**（与日记/档案同样的门禁，复用 `main.gd` 里现成的那套「有浮层就不处理移动」的判定，**不要新造暂停机制**，只把 M 地图加进那个判定列表）。
- 画面：全屏 `Color(0.03,0.03,0.03,0.86)` 压底 + 居中 `1200×900` 大地图（1280×720 视口装不下 1200×900 ⇒ **按视口等比缩到高 660 居中显示**，左右留边），1px 外框 `#8c7b5e`。
- 地图上叠：玩家黄点 5px + 朝向短线、地标名（1200 版图里已烘焙，不用再画文字）、右上角 `1926` 年份、右下角提示 `M / ESC 关闭`。
- **当前帧切了就换图**（`frame_id` → 对应 `mapbig_*`）。
- 本任务**不做**：点击地图传送、缩放拖拽、图例列表。

### 6.3 门禁追加

- G6：`mapbig_*` 五张存在且都是 1200×900
- G7：`M` 打开后玩家按方向键坐标不变（世界停成立），再按 `M` 关闭后能走
- G8：`frame_id` 改变后浮层显示的是对应帧的图（比对 `MINIMAP_TEX`/`MAPBIG_TEX` 的 key）
- G9：`_mdtest/hud_check.gd` 与 `diary_check`/`archive_check`/`ending_wire_check` 全绿（浮层互不抢占按键）

### 6.4 白名单追加

新增：`scripts/map_view.gd`、`assets/ui/mapbig_a1_1926.png` … `mapbig_a5_2026.png`、`_mdtest/map_view_check.gd`
改动追加：`scenes/main.tscn`（只加一个 MapView 节点）、`scripts/main.gd`（只把 MapView 加进「有浮层不停世界以外」的判定 + `M` 键分发，diff ≤ 12 行）
