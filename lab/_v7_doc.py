# -*- coding: utf-8 -*-
"""生成 docs/FEEDBACK-east-yard-v7.md。

正文写在下面（PROSE 列表），门禁的原始输出**从 lab/_out_*.txt 原样读进来**贴，
不手抄 —— 反馈里的数字必须是脚本刚跑出来的那一份，不能靠我记。
"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read_text(p):
    """pwsh 的 Tee-Object 落盘是 UTF-16LE（BOM 有时还没有）——按 NUL 密度判，别当 utf-8 硬读。"""
    b = open(p, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff') or b.count(b'\x00') > len(b) // 10:
        return b.decode('utf-16', 'replace')
    return b.decode('utf-8', 'replace')


def raw(name, only=None, tail=None):
    p = os.path.join(ROOT, 'lab', name)
    t = _read_text(p).replace('\r\n', '\n').replace('\ufeff', '')
    lines = [ln for ln in t.split('\n')
             if 'Failed to read the root certificate store' not in ln
             and 'get_system_ca_certificates' not in ln
             and not ln.startswith('Godot Engine v')]
    if only:
        lines = [ln for ln in lines if ln.strip()]
    if tail:
        lines = lines[-tail:]
    while lines and not lines[-1].strip():
        lines.pop()
    return '\n'.join(lines)


HEAD = """
# 东街三个院子（V7）执行反馈

子代理交付：`docs/PROMPT-east-yard-exec.md`。提交 `feat(map): 东街三个院子(V7)`。

## 0. 一句话结论

东街那排「三间连栋空房」换成**三个独立院子**：一条 31 格贯通的北院墙 + 每院东西两道
院墙 + 一条 31 格贯通的南院墙，南墙上开三个 2 格宽的院门，门**钉死**（`solid:true`），
门后是空院（院内无房，理由见 §2.3）。五帧几何**逐格完全相同**，年代差只靠帧 tint 着色。

## 1. 逐帧逐 shape 改动

`data/frames.json`：`git diff --numstat` = **726/241 行**（文本级定点改写，没有用
`json.dump` 重排，除被删对象周围的空行外没有多余空白改动）。

### 1.1 删除（五帧各 3 条 house）

| 帧 | 删除 |
|---|---|
| a1..a5 | `empty_e1@[3424,1280]`、`empty_e2@[3744,1280]`、`empty_e3@[4064,1280]` |

这三间就是原来的连排空房（`_ref/houses/houses_data.json` 里 lot 9×4、纯色壳，
共用墙列 116/117、126/127，所以看着像连栋）。**`_ref/houses/houses_data.json` 一动没动**
（不在白名单，删掉 house 记录即可）。

### 1.2 新增（五帧各 11 条 rect，坐标逐帧一致）

| label | rect (px) | 格 | 作用 |
|---|---|---|---|
| 院墙 | `[3392,1280,992,32]` | x106..136 / y40 | 北院墙，**一整条 31 格** |
| 院墙 | `[3392,1312,32,128]` | x106 / y41..44 | 院1 西墙 |
| 院墙 | `[3648,1312,32,128]` | x114 / y41..44 | 院1 东墙 |
| 院墙 | `[3744,1312,32,128]` | x117 / y41..44 | 院2 西墙 |
| 院墙 | `[4000,1312,32,128]` | x125 / y41..44 | 院2 东墙 |
| 院墙 | `[4096,1312,32,128]` | x128 / y41..44 | 院3 西墙 |
| 院墙 | `[4352,1312,32,128]` | x136 / y41..44 | 院3 东墙（贴着东崖） |
| 院墙 | `[3392,1440,992,32]` | x106..136 / y45 | 南院墙，**一整条 31 格** |
| 院门 | `[3520,1440,64,32]` | x110..111 / y45 | 院1 门（钉死） |
| 院门 | `[3872,1440,64,32]` | x121..122 / y45 | 院2 门（钉死） |
| 院门 | `[4224,1440,64,32]` | x132..133 / y45 | 院3 门（钉死） |

- 院与院之间留 2 格草地（x115..116、x126..127），北端被北院墙封住、南端被南院墙封住
  ⇒ 是**看得见草、走不进去的死缝**，正是任务书 §2 那句「院墙把缝堵住」。
- 院门为什么 2 格宽：1 格 32×32 会被 `_is_standing_rect()`（`scripts/world_view.gd:402`，
  判据 `rw<=32 && rh<=64`）当成「立着的小件」扔进 `_draw_prop()`，那样画出来的是
  一块实心色块加一行「院门」二字，不是门。

### 1.3 三个热点挪位重写（五帧各 3 条，共 15 条）

| 旧 pos | 新 pos | 标题 |
|---|---|---|
| (3584,1456) gy45 | (3536,1520) gy47 | 院门 · 东街 · 钉死（一） |
| (3904,1456) gy45 | (3888,1520) gy47 | 院门 · 东街 · 钉死（二） |
| (4224,1456) gy45 | (4240,1520) gy47 | 院门 · 东街 · 钉死（三） |

旧坐标全部落在 gy45 —— 正好是新南院墙所在行，不改就会「热点压在自己新盖的墙上」。
新坐标在各自院门正前方的街面上（五帧都可站，见 §3 G5 的 `GATE_FRONT`/`HOTSPOT_REACH`）。
正文重写了：原文写的是「从窗缝看见空屋」，**空院没有窗**，改成从门缝/钉子上做文章。

## 2. 为什么院内没有放房子（这条要么接受，要么改 G3）

### 2.1 可用地带只有 6 行

用 `lab/_v7_band.py` 拿「实心 + 路面」口径逐帧扫 x95..136，**五帧同时空闲的唯一直条是
x106..136 × y40..45（31 列 × 6 行）**，往上一格就撞 G3：

- a4/a5 的 `market` lot `[0,0,41,27]` @gx77,gy10 ⇒ 外扩 2 格 = **x75..120 / y8..39**；
  北院墙上移到 y39 就落进 market 的 lot+2，`NEWSOLID ∩ lot+2 = 0` 当场红。
- a1–a3 的 `lu_house` lot @gx82,gy24 19×12 ⇒ lot+2 = x80..102 / y22..38，同理卡住 y38。

### 2.2 没有任何房族塞得进 7×4 的院腔

`houses_data.json` 里最小的是 `zhou`（lot **11×6**，美术 12×8）；其余 lu/mill/zheng 19/17×12、
toyshop 20×19、school 37×29、market 41×27、shen ≥19×12。要套 zhou 得 13 格宽院，
三个院子加两条 2 格缝 = 3×13+2×2 = **43 列 > 31 列**。

### 2.3 「院墙里一间房」与 G3 字面互斥（写进反馈，不是偷懒）

围一圈院墙=该房 lot 再外扩 1 格，必然落进它自己的 **lot+2**。所以「院墙围着一间房」和
「`NEWSOLID ∩ (lot+2) = 0`」不可能同时成立。任务书 §2 自己留了「或空院」的口子，
这里走空院，并在 §6 标为需要裁定的一条。

## 3. 渲染/烘焙改动（4 个文件）

| 文件 | 改动 |
|---|---|
| `scripts/asset_draw.gd` | `SCENE_FILES` 加 `"wall_courtyard": "assets/village/scene/wall_courtyard.png"`（五帧共用一张，年代差走帧 tint） |
| `scripts/world_view.gd` | `_draw_back()` 的 rect 分支在 `label != ""` 之前插 `elif label == "院墙" or label == "院门": _draw_yard_wall(...)`；新增 `_draw_yard_wall()` / `_draw_yard_gate()` / `_mulc()` |
| `tools/world_scene_spec.gd` | `classify()` 加「院墙」→`{Overlay, yard_wall}`、「院门」→`{Overlay, yard_gate}`；`kind_texture()` 两档都回院墙瓦；`OVERLAY_Z` 各 -82 |
| `tools/bake_world_scene.gd` | 新增 `_mk_tiled_rect()`（世界坐标 1:1 平铺的 Polygon2D），`_bake_overlay` 的 rect 分支让院墙/院门走它（`_mk_sprite` 会把一张 32px 瓦抻成 992px 宽，砖缝全糊）；新增 `const GATE_WOOD := Color("#b79178")` 把门压成木色 |

画法：墙顶按 32px 瓦平铺、整块**抬 12px**，南立面用同一张瓦压暗 0.55 再平铺，顶沿 2px 亮线。
抬 12px 这个数是挑过的 —— 玩家半径 14 > 12，贴墙走路时脚线永远在墙顶之上，
所以院墙可以留在背景层，不会出现 house 那条 L9「人站在墙上」。
""".lstrip('\n')

TAIL_1 = """
### 3.1 返工过一次：南墙必须贯通

第一版是三院各一段 9 格南墙，中间留 2 格洞口好看。"连排内部不可达"当场红：

```
EASTROW 连排内部不可达 FAIL reached=12
```

那两条 2 格缝从街面一路通到北院墙（2 格 × 4 行 × 2 条 = 16 格，实测 reached=12）。
改成**一条 31 格贯通的南墙**、三个院门画在它之后盖上去，缝才变成死格。

## 4. G1–G6 原始输出

### G1 五帧实心逐格一致（`lab/_v7_verify.py`，FAILS 0）

v6 的 `lab/_v6_verify_ring.py` 只把 `label=="崖"` 当「新增实心」，院子会从它的
G3/G4/热点检查里静默溜过去 —— 所以另起 `lab/_v7_verify.py`：把院子自己的格子当新增实心，
重跑同一批禁入图，并补三条院子专属断言。口径（`_dress_v4_verify.cells_probe` 的 28px 探针
实心 + `cells_center` 判路）与 v6 完全一致。

```
{VERIFY7}
```

v6 那套也跑了，只剩一条**为 v6 前提写的**断言红：

```
{V6}
```

`接线 10 格全在 e3 lot+2 内` 是 empty_e3 还在时的规则（那 10 格靠 e3 的 lot+2 兜着）；
e3 按 §2 删掉之后 `in_lot2=0 in_dress=10` —— **10 格全在崖里**，正是它该在的地方。
`lab/_v7_verify.py` 把这条换成 `EASTROW 接线 10 格全在崖里`（OK）。

关于 `lab/_solids_*.json`：v6 的做法是先把崖从 frames.json 里 strip 出来再 dump，
v7 时 `lab/_strip_dress.py --strip` 已经跑不动（a1 形状数组第 12272 字节有一处 v6 期遗留的
多缩进，格式断言当场失败）。改成 `lab/_v7_dump_rest.gd` **内存里过滤**崖再交给 `FrameData`，
文件本身一个字节不动，输出仍写 `lab/_solids_<fid>.json`（语义=引擎口径的非崖实心），
所以 v6 脚本的 `ENGINE_REST` 一行没改就继续有效。

### G2 东街仍然封死（`lab/_v7_g2.py`，FAILS 0）

从三个院门正前方的街面各推 200 步，和 HEAD 的帧表对拍：`through` = 新打开的格数。

```
{G2}
```

`through=0 / fresh=0 / leak=0`：没有一格是新打开的；`lost=48` 全落在
x106..136 / y40..46 这一块（旧连排之间的缝 + 院腔），`stray=0`。

### G3 所有房屋 lot+2 不被侵占

见 G1 输出里每帧五条：`YARD∩LOT2 / YARD∩LOT1 / YARD∩HOT / YARD∩NPC / YARD∩ROAD / YARD∩START`，
全部 `n=0`。崖一侧另有 `NEWSOLID∩LOT2`（v6 原逻辑）同样全绿。

### G4 六个回归

```
{GREYBOX}

{SCENEBAKE}

{PHASING}

{NPC}

{SORT}

{HEARSAY}
```

- **standable / to_a5：10031 / 8543 → 10005 / 8517**（各 -26）。差值是院子封死的死缝与院腔。
- `scene_bake` 是重烘五帧之后跑的（`fails=0 checks=3190`）。

### G5 截图

```
{SHOT}
```

- `lab/_shots/v7_east_a1.png`（1926）、`lab/_shots/v7_east_a5.png`（2026）同机位；
- `lab/_shots/v7_east_zoom.png` = 从 `v7_east_all.png` 裁 530×220 再 **NEAREST ×6**。
  世界是 1:1 像素绘制的（`draw_*` 直接用世界像素），开大窗口只会看到更大范围、不是变焦，
  所以「6× 特写」只能对真实渲染结果做像素级放大（`lab/_v7_zoom.py`）。

### G6 五帧顶视图

```
{MAPLABEL}
```

## 5. 我认为还丑的三处

1. **院腔是裸地**：院内没有房子也没有院子地面，a1–a3 是草地、a4/a5 是水泥色，
   和院墙外面一模一样 —— 远看就是「拿墙圈了三块地」，不像有人住过的院子。
   要治得给院腔加一块非实心的院子底（新 label 或新瓦），这轮不在白名单里。
2. **竖院墙的砖纹像梯子**：1 格宽的墙按 32px 瓦平铺，夯土的「顶行受光 / 底行积土」
   变成一格一横条，四格叠起来像竹梯。横墙没这个问题。
3. **长墙南立面的暗带偏重**：31 格长墙的南立面压暗 0.55，在 a4/a5 的浅灰地面上
   是一条很显眼的深褐横带，比房子墙脚的阴影重。

## 6. 下一轮最可能被否的三个点

1. **「院里怎么没有房」** —— §2 的字面要求。数学上塞不进（§2.2）、G3 上互斥（§2.3），
   但用户可能直接要「不管 G3，给我把 zhou 塞进去」。可行方案：三个院子往西扩到 x96 起
   （西边那条带五帧也空），院宽 13 格，塞 zhou（lot 11×6），代价是 G3 必须放宽成
   「只查别的房子的 lot+2，不查自己的」。
2. **院门看不出「钉死」** —— 现在是程序画的木板门 + 交叉钉条 + 铁钉，1:1 下只有 64×32 px，
   远看就是一块棕色方块。用户要「一眼看出钉死」得给门单独做瓦（这轮明确不新增美术）。
3. **三个院子太像** —— 几何逐格一致是门禁要求（G1），但代价是三帧之间只有 tint 差；
   用户很可能要「每个院子破得不一样」（塌一角 / 缺一段墙）——那会直接顶掉五帧逐格一致，
   得先裁定究竟是「同址不同年代」还是「同址同一年代的三个院子」。

## 7. 环境坑（给下一个在这个仓库干活的人）

- **`cmd /c "\\"<godot>\\" --headless ... > out.txt 2>&1"` 在这个 harness 的 pwsh 里不会真跑**：
  stderr 只冒一句 `'\\' is not recognized as an internal or external command`，没有退出码、
  输出文件**不被重写** —— 你读到的是上一次的旧文件，结论全错（这轮因此白查了一轮）。
  改用 `lab/_run.cmd <out> <args...>`（纯 ASCII，末尾打 `EXIT=`），每次核对 `EXIT=` 与 mtime。
- `lab/_run_win.cmd` 是同一份去掉 `--headless` 的版本，截图必须用它（headless 没有 framebuffer）。
- 读 `user://` 前要 `$env:APPDATA="$PWD\\lab\\_userdata"`。
- 改 `assets/**` 或 `data/frames.json` 之后跑 GDScript 探针前先 `--import`，否则读 `.godot/imported` 缓存。
- PowerShell 不支持 `python - <<EOF`（报「缺少文件规范」）⇒ 一律先写 .py 再跑。
- 别用 PowerShell 的 `>` 写代码文件（UTF-16 会毁文件）；还原用 `cmd /c "git show HEAD:<path> > <path>"`。
"""


def structdiff():
    """只贴 a1 那一段完整 diff（a2..a5 逐字相同）+ 五帧 shapes 计数，别把同样的 111 行抄五遍。"""
    lines = raw('_out_v7structdiff.txt').split('\n')
    out, count, seen = [], [], 0
    for ln in lines:
        if ln.startswith('a') and 'shapes' in ln:
            count.append(ln)
            seen += 1
            if seen == 1:
                out.append(ln)
            continue
        if seen <= 1:
            out.append(ln)
    while out and not out[-1].strip():
        out.pop()
    return ('\n'.join(out)
            + '\n\n五帧 shapes 计数（删 3 加 11，坐标逐字相同）：\n'
            + '\n'.join('  ' + c for c in count)
            + '\n\n（a2..a5 各段的增删清单与上表逐字一致，只有 shapes 计数不同 —— 五帧用的'
              '是同一组坐标，这也是 G1 `YARD_RECT 五帧坐标逐格相同` 断言的内容。）')


def main():
    body = (HEAD
            + '\n## 3.0 结构 diff（HEAD → 工作区，`lab/_v7_structdiff.py`）\n\n```\n'
            + structdiff()
            + '\n```\n'
            + TAIL_1.format(
                VERIFY7=raw('_out_v7verify.txt'),
                V6=raw('_out_v6verify.txt', tail=25),
                G2=raw('_out_v7g2.txt'),
                GREYBOX=raw('_out_greybox.txt', only=True, tail=8),
                SCENEBAKE=raw('_out_scene_bake.txt', only=True, tail=3),
                PHASING=raw('_out_phasing.txt', only=True, tail=3),
                NPC=raw('_out_npc.txt', only=True, tail=3),
                SORT=raw('_out_sort.txt', only=True, tail=3),
                HEARSAY=raw('_out_hearsay.txt', only=True, tail=12),
                SHOT=raw('_out_v7shot.txt', only=True, tail=4),
                MAPLABEL=raw('_out_maplabel.txt', only=True, tail=6)))
    p = os.path.join(ROOT, 'docs', 'FEEDBACK-east-yard-v7.md')
    io.open(p, 'w', encoding='utf-8', newline='\n').write(body)
    print('WROTE %s %d bytes' % (p, len(body.encode('utf-8'))))


main()