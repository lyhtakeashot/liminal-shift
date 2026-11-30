# -*- coding: utf-8 -*-
import io
p = "docs/FEEDBACK-l10n-text.md"
s = io.open(p, encoding="utf-8").read()
a = "| `_mdtest/title_check.gd` | +19/−5 | 两个入口 → 三个入口（见 §6.4） |"
b = "| `_mdtest/title_check.gd` | +37/−5 | 两个入口 → 三个入口；新增 T1f 真点一次语言按钮（见 §8.3） |"
assert s.count(a) == 1
s = s.replace(a, b)

a = """3. **`title_check.gd` 我改了**：原断言「标题页一共只有 2 个按钮」与语言按钮直接冲突。改成 3 个按钮，并补了语言按钮的文案 / 位置（夹在新游戏和退出之间）/ 可点性，以及 ↑↓ 焦点走 Start → Language → Quit 的顺序。改后 `TITLE_CHECK_DONE fails=0`。"""
b = """3. **`title_check.gd` 我改了**：原断言「标题页一共只有 2 个按钮」与语言按钮直接冲突。改成 3 个按钮，并补了语言按钮的文案 / 位置（夹在新游戏和退出之间）/ 可点性，以及 ↑↓ 焦点走 Start → Language → Quit 的顺序；另加 T1f —— 真的 `emit_signal("pressed")` 点一次，断言整页文案变成 English（`New Game` / `SHIFT` / `Language · English`），再点一次逐字还原。改后 `TITLE_CHECK_DONE fails=0`（`EXIT=0`）。"""
assert s.count(a) == 1
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("doc updated")
