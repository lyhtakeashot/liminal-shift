# -*- coding: utf-8 -*-
import io

# 1) title_screen.gd 缩进修好
p = "scripts/title_screen.gd"
s = io.open(p, encoding="utf-8").read()
a = ('\t\tbtn.focus_neighbor_bottom = NodePath("")\n'
     '\t# 语言按钮要在一行里放下「中文 / English」两种写法，字号降一档才不撑破 300 宽。\n'
     '\tif b == lang_button:\n'
     '\t\tbtn.add_theme_font_size_override("font_size", 20)\n')
b = ('\t\tbtn.focus_neighbor_bottom = NodePath("")\n'
     '\t\t# 语言按钮要在一行里放下「中文 / English」两种写法，字号降一档才不撑破 300 宽。\n'
     '\t\tif b == lang_button:\n'
     '\t\t\tbtn.add_theme_font_size_override("font_size", 20)\n')
assert s.count(a) == 1
io.open(p, "w", encoding="utf-8", newline="\n").write(s.replace(a, b))
print("title_screen indentation fixed")
