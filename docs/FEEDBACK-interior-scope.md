# FEEDBACK · 室内缩放的取景口径（门格 / 操场）— 2026-12-01

用户实测原话：

> 我算是知道摄像头缩放的 bug 出现在哪里了。在门的位置。学校的大门被判定为室内了，
> 但是操场是室外啊，这应该是 bug 的由来。学校进行缩放的时候，应该不管操场，
> 因为操场应该算作户外。

两件事都改了：**门格不再一律算室内**、**取景框只框室内房间**。改动只在
`scripts/world_view.gd`（室内集合 / 房间分类 / 取景框）与 `scripts/camera_rig.gd`
（缩放公式 + 传送落位），`_draw_*` 一行没动。

## 1. 取证（改前）

探针 `lab/_probe_interior_scope.gd`（站门格 / 掀屋顶口径 / 房间表）与
`lab/_probe_doors3.gd`（每道门的字符与四邻）：

- 学校 `lot=[0,0,37,29]`、grid 30 行 38 列。门字符 7 处：`D` 在 (16,4)(20,4)(18,9)
  (24,13)(12,14)**(18,18)**，`G` 在 (37,23)(37,24)。
- **大门 D(18,18)：北侧 (18,17) 是门厅 `'.'`，南侧 (18,19) 是操场 `'.'`** ——
  旧口径把 `'.'/'D'/'G'` 全算室内 ⇒ 一踏上门格就 `interior_house=school`，
  缩放 0.6618 + 黑幕，而门外就是户外操场。这就是用户报的现象。
- 旧 `interior_lot_rect()` 直接返回 `HouseShape.lot_rect()`：
  学校 = `[P:(896,1920) S:(1216,960)]`（38×30 格，含南边 36×10 的操场），
  `_zoom_for` = 0.6618。

## 2. 改法

### 2.1 门格（`world_view._interior_cells_of()`）

门是室内外之间的过渡格。判据用**门的四邻里有没有真户外格（色键 `yard`/`field`）**：

- 有 ⇒ 这道门通向户外，**不算室内**。学校大门 (18,18)（南邻操场）、
  院门 (37,23)(37,24)（西邻操场）落进这一类。
- 没有 ⇒ 门两侧都是室内（四合院翼角那 6 道 `D`），**仍算室内**，
  这正是 `interior_ring_check` B 段要求的行为。

注意用的是 `yard`/`field`（`_is_outdoor_key`），**不是** `_is_open_room`
（后者把名字带「廊」的连廊也算户外）—— 否则教室里贴着连廊的门会被误剔。

掀屋顶口径 `_build_inside_cells()`（`_draw_*` 用）**未改**，`D`/`G` 仍在里面
（学校 912 格），门禁 S1e 锁住这一点。

### 2.2 取景框（`world_view.interior_lot_rect()` → `_interior_frame_rect()`）

函数名保留（相机和多个测试都调它），口径改成：

```
取景框 = `_interior_cells_of()` 的包围盒（世界坐标）→ grow(INTERIOR_FRAME_PAD=64)
        → 再让开户外房间（_clip_off_outdoor）
```

`_clip_off_outdoor()`：留白 64px 往下铺会压进操场第一排（学校实测压 32px），
所以户外房间（yard/field）只压到框的**边**上时，把那条边收回到房间边上；
**整个被室内包住**的（四合院天井）不动 —— 矩形框挖不了洞，那是取景框的固有限制。

### 2.3 缩放公式（`camera_rig._zoom_for()`）

旧公式在「两条边都放得下」时硬回 1.0（`(a>b)==(c>d) ⇒ 1.0`）。留着它，学校室内
1152×544 永远算出 1.0，`INTERIOR_ZOOM_MARGIN` 这条「整块室内 + 四边各 64px」的
口径就没落地（取景框左右余量 0px，屋子被顶到屏幕边缘）。改为：

- **两条边都放不下** ⇒ 1.0（market 的逐轴夹取靠这条，`camera_axis_check` T5 锁着）；
- 其余照公式 `min(1280/(w+128), 720/(h+128))` 算，夹 `[0.55, 1.0]`。
  放得宽松的房子算出来 >1，夹到 1.0，与旧口径逐位相同。

### 2.4 传送（`camera_rig._process()`）

`_teleport`（一帧玩家跳 >32px）此前只在限速分支里生效；常规分支仍是 lerp，
于是「从门格传送出去」这类会变成一帧 183px 的追赶（`camera_jitter_check` J5 红）。
改成传送那一帧直接 `offset = _clamp(target)`。

## 3. 改后数字

学校纵扫（x=18，格坐标）：

| 格 | 改前 interior_house | 改后 |
|---|---|---|
| (18,16)(18,17) 门厅 | school | **school** |
| (18,18) 大门 `D` | school | **「」户外** |
| (18,19)(18,20) 操场 | 「」（旧口径操场本身已是户外） | 「」 |

- 学校取景框：`[P:(864,1888) S:(1280,640)]`（改前 lot 1216×960），
  倍率 **0.9091**（改前 0.6618）。
- 操场（field 房间 `[P:(32,608) S:(1152,320)]`）格心与四角格心都不在框内。
- 学校室内格 525（改前 520，多出的 5 道内门）。

逐栋取景框 / 倍率（改后，探针 `lab/_pz4.txt`；倍率按未让开留白的框算，
学校实际被 `_clip_off_outdoor` 收到 1280×640 ⇒ 0.9091）：

```
mill_a1 544x448 1.0     shen_a1 544x448 1.0     zhou_house 320x288 1.0
lu_house 544x448 1.0    mill_a2 544x448 1.0     shen_a2 800x608 0.9783
zhou_a2 320x288 1.0     lu_a2 544x448 1.0       mill_a3 480x448 1.0
shen_a3 960x832 0.75    zhou_a3 320x288 1.0     market 1408x992 1.0
shen_a4 1088x1120 0.5769  zhou_a4 672x448 1.0   zheng_a4 544x448 1.0
shen_a5 1088x1120 0.5769  toyshop 736x640 0.9375  school 1280x640 0.9091
```

侧效应（不是 bug，是「整块室内 + 64px 余量」这条口径落地后的必然结果，
改前它们在两头都被硬夹到 1.0）：`shen_a2` 1.0 → 0.9783、`toyshop` 1.0 → 0.9375、
`shen_a3` 0.8036 → 0.75、`shen_a4/a5` 0.5625 → 0.5769。其余 12 栋仍是 1.0。

## 4. 验证

新门禁 `_mdtest/interior_scope_check.gd`：**13 检查 / 0 挂**

```
PASS S1a_GATE_NOT_INTERIOR       门格 (18,18) interior_house=「」
PASS S1b_LOBBY_IS_INTERIOR       门厅 (18,17) → school
PASS S1c_FIELD_NOT_INTERIOR      操场 (18,20) → 「」
PASS S1d_ONE_CLEAN_FLIP          2px 一档从操场走到门厅：翻 1 次，漏缝 []/抢跑 []
PASS S1e_ROOF_CELLS_KEEP_DOORS   掀屋顶口径仍含门格（912 格）
PASS S1f_CAM_LIMIT_EQUALS_FRAME  camera.interior_limit == world 室内框
PASS S2a_NO_OUTDOOR_IN_FRAME     户外房间格心不在框内
PASS S2b_FRAME_COVERS_ALL_INDOOR_CELLS  525 格 bbox=[1..36]x[1..17] 全在框内
PASS S2c_FIELD_CORNERS_OUTSIDE   操场四角格心都不在框内
PASS S2d_ZOOM_FROM_FRAME         框 1280x640 ⇒ 0.9091
PASS S3a_FRAME_AND_CELLS_UNCHANGED  其余 17 栋框/格数与基线逐位一致
PASS S3b_FRAME_FROM_INDOOR_CELLS_ONLY  框只由室内格包围盒+64 得出
PASS S3c_ALL_PLACED_COVERED      17/17 栋
```

原有门禁（回归全绿）：

```
camera_zoom_check 13/0   camera_axis_check 8/0   camera_check 0 挂
camera_jitter_check 5/0  interior_check ALL PASS interior_zone_check 9/0
interior_ring_check 8/0  door_walk_check 71/116/0
greybox standable=9665 to_a5=8243 blocked_at_step=[145,118,768,391] band 240/240
```

连带跑过（都 0 挂）：door_check 29、field_walk_check、yard_entry_check 61/20 栋、
roofless_check 17、house_variant_check 41、interior_frame_switch_check、
camera_band_check、furn_cache_check、sort_check、map_view_check 63、minimap_check 52、
phase_move/phasing/hud_layout/footstep/tile_wire 16/tree_prop/floor_tex/house_art 99。

## 5. 遗留

- 四合院天井（shen_a4/a5）在取景框**内**：矩形框挖不了洞，天井仍是户外
  （`interior_house` 为「」，`interior_ring_check` D 段锁着），只是肉眼在框里。
  要真做「框也挖洞」得把取景框改成多边形，本轮不做。
- `shen_a2` / `toyshop` 两栋的倍率从 1.0 掉了 2%~6%（见上「侧效应」），
  用户在实机上没报过这两栋；如果觉得多余，可以把 `INTERIOR_ZOOM_MARGIN` 调小
  （比如 32），但那样学校的取景框就成了 1280×608、倍率 0.9615，来回改容易再抖。
- 门格口径本身依赖房间表（`color_key`）；以后新房子若把「门厅」写成 `yard`，
  那道门会被判成户外 —— 房间表是这条规则的唯一输入。