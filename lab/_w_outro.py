# -*- coding: utf-8 -*-
import io
p = "scripts/ending_outro.gd"
s = io.open(p, encoding="utf-8").read()
subs = [
 (1, 'const EndingStore = preload("res://scripts/ending_store.gd")\n',
  'const EndingStore = preload("res://scripts/ending_store.gd")\n'
  '# 语言：走 static 入口（本文件**不能**在编译期碰 autoload 全局名，见文件头 61-63 行）。\n'
  'const L10nS = preload("res://scripts/l10n.gd")\n'),
 (1, '\t_choice = c\n', '\t_choice = L10nS.l10n_t(c)\n'),
 (1, '\tdraw_string(font, Vector2(0.0, y0 + 62.0 * UI), HINT, HORIZONTAL_ALIGNMENT_CENTER,\n',
  '\tdraw_string(font, Vector2(0.0, y0 + 62.0 * UI), L10nS.l10n_t(HINT), HORIZONTAL_ALIGNMENT_CENTER,\n'),
]
for n, a, b in subs:
    assert s.count(a) == n, (s.count(a), n, a[:60])
    s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ending_outro.gd ok")
