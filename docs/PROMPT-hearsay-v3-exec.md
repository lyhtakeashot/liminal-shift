# H3 · 旁听交互改造：一次一句 + 空格/鼠标推进 + 播放期间锁移动

> 签发：lead 2026-11-27 19:20（用户 m02996 口述需求）
> 前置：H2 已把旁听改成「按 E 才开腔、配音播完才出下一行」（`c799033`）。
> 本次只改**交互节奏**，不改台词、不改 zone 坐标、不改配音文件。

---

## 1. 用户原话（需求来源）

> 在旁听的时候要禁用移动键只保留鼠标和空格，这两个是相同的功能，就是继续对话，
> 这样就不用考虑说话的内容被堆叠到一起出现听不到任何内容的事情了。
> 与此同时需要修改的内容是，字幕一次只出一句话。

## 2. 要做成什么样（四件事）

1. **一次只显示一行**——现在的四方行字幕框改成"当前这一句"的框，高度随行数（=1）收紧。
2. **空格 与 鼠标左键 是同一个功能：继续**。两者都只在"这一行已经说完"时才推进；
   说完之前按，视为"跳过这一行的配音"，立刻进入等待态（不要吞键）。
3. **播放期间禁用移动**：WASD / 方向键不驱动玩家（角色原地不动），不改变朝向。
4. **推进到结尾**：最后一行推进后关闭旁听。

## 3. 状态机（必须按这个写，便于测试断言）

```
IDLE        不在任何 zone 内，或不在旁听
PROMPT      在 zone 内、未开腔，只显示〔有人在说话〕按 E 听
LINE(i)     正在播第 i 行：typewriter 出字 + 语音第 i 条
WAIT(i)     第 i 行已说完（typewriter 完成 且 语音播完/无配音），等空格或点击
```

- `PROMPT` 按 E → `LINE(0)`。
- `LINE(i)` 期间按 空格/左键 → 立刻 `_stop_voice()` 并置 `_typewriter_done = true`，
  当帧进入 `WAIT(i)`（即"跳过本行配音"）。
- `WAIT(i)` 按 空格/左键 → `i+1 < 4` 则 `LINE(i+1)`；否则关闭（`IDLE`）。
- `LINE`/`WAIT` 期间按 E 或 Esc → 立刻关闭（E 不再"推进"，只开关）。
- 走出半径 / 时间轴切片 / 世界停（`_world_paused()`）→ 立刻关闭（沿用 H2 的四种收场）。
- 冷却 `COOLDOWN=1.5` 语义不变：只有「播放期间走开/关掉」才计冷却，正常看完不计。

## 4. 输入分发（`scripts/main.gd`）

- E 键既有分发链**保持**：旁听最优先（`hearsay.interact()` 返回 true 就不再拣东西）。
- 播放期间（`hearsay.is_open()`）：
  - `ui_accept`（空格）与鼠标左键 → 转给 `hearsay.advance()`；
  - 移动（WASD / 方向键 / 摇杆轴）→ **直接丢弃**，`player` 不收到输入；
  - Esc → `hearsay.close()`。
- 必须保证：关闭后**同一帧的移动输入不被吞**（否则会出现"关掉后要走一下才动"的粘滞感）。
- 鼠标左键：界面里有其它可点区域（归档表 / 结局表单）时，只在旁听播放期间才拦截，
  其它时候保持原行为。

## 5. 渲染（`scripts/hearsay.gd:_draw_lines()`）

- 只画当前行一个文本框；框宽沿用 `BOX_W=520`，高度 = `PAD_Y*2 + LINE_H`（单行）。
- 说话人前缀（甲/乙）保留，颜色沿用 `COL_A`/`COL_B`。
- `WAIT` 态在框右下角画一个"继续"提示：`▽ 空格 / 点击`（小字号、`COL_B`，不要闪烁动画）。
- 位置：框下沿仍距屏幕底边 `BOTTOM_GAP=40`。

## 6. 必须新增/修改的公开接口（测试要用）

```gdscript
func is_open() -> bool            # LINE 或 WAIT 都算 open
func advance() -> bool            # 空格/左键统一入口；推进成功或关闭都返回 true
func close() -> void              # E / Esc / 走开 / 切换：立刻收
func state_name() -> String       # "IDLE" / "PROMPT" / "LINE" / "WAIT"（仅供门禁读）
```

`is_showing()` 语义保持「逻辑上正在说话」= `LINE` 或 `WAIT`（H4/H5 旧断言只读它）。

## 7. 门禁（`_mdtest/hearsay_check.gd`，允许改写既有断言）

| 编号 | 断言 |
|---|---|
| H1 | 进半径只 `PROMPT`，**不自动开腔**（0 条 `line_started`） |
| H2 | `LINE(i)` 期间**画出来的行数 == 1**（用 `_lines` 长度 + 一个 `drawn_lines` 计数断言） |
| H3 | `advance()` 在 `LINE` 态 = 跳过本行进入 `WAIT`；在 `WAIT` 态 = 进下一行 |
| H4 | 空格与左键**等价**：两条路径推进后的 `state_name()` 与 `_line_i` 完全一致 |
| H5 | 语音与字幕一一对应：`line_started(scene,i)` 的 i 序列必须是 0,1,2,3 且**不重叠**（前一条 `voice_stopped` 之后才有下一条，除非被 advance 跳过） |
| H6 | 播放期间玩家位置不变：模拟 60 帧移动输入，`player.position` 位移 == 0 |
| H7 | 最后一行 `WAIT` 再 `advance()` → 关闭（`is_open()==false`，`_cool>0` 不要求） |
| H8 | 走出半径 / 切轴 / 世界停 → 立刻关闭且 `voice_stopped` 已发生 |
| H9 | 六套回归全绿 + greybox 逐位不变（`standable=15101`、`to_a5=13613`、`blocked_at_step=[145,155,793,395]`、`solids=238/299/379/649/834`） |

`_mdtest/audio_wire_check.gd` 的 A1-5/A1-6/A1-7 是按 H2 的自动推进写的，
本次允许你们按新语义改写（断言"没有自动推进"），但 **A1-1/2/3/4/8 一个字都不许动**。

## 8. 白名单

- `scripts/hearsay.gd`
- `scripts/main.gd`
- `_mdtest/hearsay_check.gd`
- `_mdtest/audio_wire_check.gd`（只许改 A1-5/6/7）
- `docs/FEEDBACK-hearsay-v3-exec.md`（新建）

**禁碰**：`data/frames.json`、`data/npc.json`、`scripts/world_view.gd`、`scripts/audio.gd`、
`assets/**`、`project.godot`。不许 push，不许 `git add -A`。

## 9. 环境（照抄，别自己发明）

```bat
"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path . -s res://_mdtest/hearsay_check.gd > lab\_out_hear.txt 2>&1
```

- PowerShell 的 `Start-Process -RedirectStandardOutput` 和 `& $godot` 在这个沙箱里都会 Access denied，
  必须用 `cmd /c "<上面那行>"` 再 `Get-Content`。
- 控制台是 GBK，只认英文关键字输出。
- 改过 `assets/**` 才需要先 `--import`；本次不动 assets。

## 10. 交付

commit 一次（中文标题，说明"一次一句 + 空格/点击推进 + 播放期间锁移动"），
最后写 `docs/FEEDBACK-hearsay-v3-exec.md`：改了什么、H1–H9 实测数字、
你认为还没做到的、以及有没有踩到我没预料到的坑。