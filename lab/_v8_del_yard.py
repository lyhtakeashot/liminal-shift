# -*- coding: utf-8 -*-
"""删掉 world_view.gd 里 v7 的 _draw_yard_wall / _draw_yard_gate 两个函数（含注释块）。"""
import io
p = r"scripts\world_view.gd"
src = io.open(p, encoding="utf-8").read()
lines = src.split("\n")
i = next(k for k, l in enumerate(lines) if l.startswith("## v7 东街院子：院墙 / 院门"))
j = next(k for k, l in enumerate(lines)
         if k > i and l.strip() == "draw_rect(face, dark, true)")
assert lines[j + 1] == "" and lines[j + 2] == "", (repr(lines[j + 1]), repr(lines[j + 2]))
assert lines[i - 1] == "" and lines[i - 2] == "", "前一条函数后应有 2 空行"
assert any(l.startswith("func _draw_yard_wall") for l in lines[i:j])
assert any(l.startswith("func _draw_yard_gate") for l in lines[i:j])
out = lines[:i] + lines[j + 3:]
io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(out))
print("deleted lines %d..%d (%d lines), now %d lines" % (i + 1, j + 3, j + 3 - i, len(out)))