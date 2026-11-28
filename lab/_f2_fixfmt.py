# -*- coding: utf-8 -*-
"""把 diary_check.gd 里的 GDScript 不支持的 %r 换成 %s（Godot 只认 %s %d %f %x %o %c）。"""
p = "_mdtest/diary_check.gd"
s = open(p, encoding="utf-8").read()
before = s.count("%r")
s = s.replace("= %r（期望 %r）", "= %s（期望 %s）")
s = s.replace("（key 都是 %r）", "（key 都是 %s）")
s = s.replace("右页标题 %r（没有真本可对照）", "右页标题 %s（没有真本可对照）")
s = s.replace("（标题 %r）", "（标题 %s）")
s = s.replace("（%r）", "（%s）")
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("before", before, "after", s.count("%r"))