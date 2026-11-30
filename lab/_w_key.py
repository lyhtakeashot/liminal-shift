# -*- coding: utf-8 -*-
import io
# 补一个拼出来的标题：mill_a2 的门牌是「磨坊 → 粮站」
p = "scripts/l10n_en.gd"
s = io.open(p, encoding="utf-8").read()
a = '\t"磨坊 · 院里": '
i = s.find(a)
assert i > 0, "anchor not found"
line_start = s.rfind("\n", 0, i) + 1
line_end = s.find("\n", i) + 1
line = s[line_start:line_end]
new = "\t\"磨坊 → 粮站 · 院里\": \"Mill → Grain Station · yard\",\n"
s = s[:line_end] + new + s[line_end:]
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("added:", new.strip())
print("prev line:", line.strip()[:60])
