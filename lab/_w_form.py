# -*- coding: utf-8 -*-
import io
p = "scripts/ending_form.gd"
s = io.open(p, encoding="utf-8").read()
subs = [
 (1, 'const EndingReport = preload("res://scripts/ending_report.gd")\n',
  'const EndingReport = preload("res://scripts/ending_report.gd")\n'
  '# 语言：走 static 入口（`-s` 单测里 autoload 全局名注册晚于编译）。\n'
  '# 只包「画出来的字」：坐标 / 布局常量一个都没动。\n'
  'const L10nS = preload("res://scripts/l10n.gd")\n'),
 (1, '\tdraw_string(font, Vector2(p.position.x + 10.0 * UI, p.position.y + 14.0 * UI),\n'
  '\t\t"结案归档表 · 第七十二万三千零一卷",\n',
  '\tdraw_string(font, Vector2(p.position.x + 10.0 * UI, p.position.y + 14.0 * UI),\n'
  '\t\tL10nS.l10n_t("结案归档表 · 第七十二万三千零一卷"),\n'),
 (1, '\tvar who := "归档员 %s" % String(rep["archivist"])\n',
  '\t# 先翻译再量宽：英文比中文长，量错会把进度条顶出去\n'
  '\tvar who := L10nS.l10n_t("归档员 %s") % String(rep["archivist"])\n'),
 (1, '\tvar prog := "已填 %d/%d" % [filled_count(), fill_total()]\n',
  '\tvar prog := L10nS.l10n_t("已填 %d/%d") % [filled_count(), fill_total()]\n'),
 (1, '\tdraw_string(font, Vector2(p.position.x + COL_YEAR_X * UI, ty), "年份",\n',
  '\tdraw_string(font, Vector2(p.position.x + COL_YEAR_X * UI, ty), L10nS.l10n_t("年份"),\n'),
 (1, '\tdraw_string(font, Vector2(p.position.x + COL_M_X * UI, ty), "动机形态",\n',
  '\tdraw_string(font, Vector2(p.position.x + COL_M_X * UI, ty), L10nS.l10n_t("动机形态"),\n'),
 (1, '\tdraw_string(font, Vector2(p.position.x + COL_I_X * UI, ty), "故意形态",\n',
  '\tdraw_string(font, Vector2(p.position.x + COL_I_X * UI, ty), L10nS.l10n_t("故意形态"),\n'),
 (2, '\t\telse:\n'
  '\t\t\tdraw_string(font, Vector2(r.position.x, base), val,\n'
  '\t\t\t\tHORIZONTAL_ALIGNMENT_CENTER, r.size.x, FONT,\n'
  '\t\t\t\tColor(0.96, 0.86, 0.64) if focused else Color(0.86, 0.83, 0.75))\n',
  '\t\telse:\n'
  '\t\t\t# val 是 EndingStore 里的中文选项串（存盘也仍是中文），只在画的时候翻。\n'
  '\t\t\tdraw_string(font, Vector2(r.position.x, base), L10nS.l10n_t(val),\n'
  '\t\t\t\tHORIZONTAL_ALIGNMENT_CENTER, r.size.x, FONT,\n'
  '\t\t\t\tColor(0.96, 0.86, 0.64) if focused else Color(0.86, 0.83, 0.75))\n'),
 (1, '\t\tdraw_string(font, Vector2(p.position.x + COL_YEAR_X * UI, base),\n'
  '\t\t\tString(labels.get(field, field)),\n',
  '\t\tdraw_string(font, Vector2(p.position.x + COL_YEAR_X * UI, base),\n'
  '\t\t\tL10nS.l10n_t(String(labels.get(field, field))),\n'),
 (1, '\tdraw_string(font, Vector2(x, y + 10.0 * UI), "卷宗 %s" % String(rep["case_no"]),\n',
  '\tdraw_string(font, Vector2(x, y + 10.0 * UI), L10nS.l10n_t("卷宗 %s") % String(rep["case_no"]),\n'),
 (1, '\tdraw_string(font, Vector2(x, y + 10.0 * UI + big + 2.0 * UI), "地点 %s" % String(rep["place"]),\n',
  '\tdraw_string(font, Vector2(x, y + 10.0 * UI + big + 2.0 * UI), L10nS.l10n_t("地点 %s") % String(rep["place"]),\n'),
 (1, '\t\t"事件 %s" % String(rep["event"]),\n',
  '\t\tL10nS.l10n_t("事件 %s") % String(rep["event"]),\n'),
 (1, '\tdraw_string(font, Vector2(x, sep_y - 4.0 * UI), "记完之后，二选一",\n',
  '\tdraw_string(font, Vector2(x, sep_y - 4.0 * UI), L10nS.l10n_t("记完之后，二选一"),\n'),
 (1, '\t\t"记述（按你填的念）",\n',
  '\t\tL10nS.l10n_t("记述（按你填的念）"),\n'),
 (1, '\tdraw_string(font, Vector2(p.position.x + 8.0 * UI, y1), FOOTER_HINT,\n',
  '\tdraw_string(font, Vector2(p.position.x + 8.0 * UI, y1), L10nS.l10n_t(FOOTER_HINT),\n'),
 (1, '\tdraw_string(font, Vector2(p.position.x + 8.0 * UI, y2), FOOTER_PAUSED,\n',
  '\tdraw_string(font, Vector2(p.position.x + 8.0 * UI, y2), L10nS.l10n_t(FOOTER_PAUSED),\n'),
]
for n, a, b in subs:
    assert s.count(a) == n, (s.count(a), n, a[:60])
    s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ending_form.gd ok")
