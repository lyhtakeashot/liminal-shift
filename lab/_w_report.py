# -*- coding: utf-8 -*-
import io
p = "scripts/ending_report.gd"
s = io.open(p, encoding="utf-8").read()
subs = []

subs.append((
 "static func build(st: Dictionary) -> Dictionary:",
 "static func build(st: Dictionary) -> Dictionary:"))

# 1. 顶部：加 static 语言入口
subs.append((
 "\n\n## 变体分流",
 "\n\n# ---- 语言 -----------------------------------------------------------------\n"
 "# 翻译发生在 **build() 内部**：记述区的文本由这里产出行，draw 端再包 t() 就晚了\n"
 "# （模板已被插值成整句，查不到 key）。`-s` 单测里 autoload 全局名注册晚于编译，\n"
 "# 所以走 l10n.gd 的 static 入口。\n"
 "static func _tr(zh: String) -> String:\n"
 "\treturn L10nS.l10n_t(zh)\n\n\n"
 "## 变体分流"))

# 2. fixed_lines 模板
subs.append((
 '\t\t\tout.append("第%s起无起意。" % _cn(i + 1))',
 '\t\t\tout.append(_tr("第%s起无起意。") % _cn(i + 1))'))
subs.append((
 '\t\t\tout.append("第%s起无死者。" % _cn(i + 1))',
 '\t\t\tout.append(_tr("第%s起无死者。") % _cn(i + 1))'))

# 3. exit_text
subs.append((
 '\t\t\treturn "本案已归档。\\n世界刑侦陈列馆 · 第七十二万三千零一卷"',
 '\t\t\treturn _tr("本案已归档。\\n世界刑侦陈列馆 · 第七十二万三千零一卷")'))
subs.append((
 '\t\t\treturn "本案存疑。\\n第七十二万三千零一卷 · 暂列待考"',
 '\t\t\treturn _tr("本案存疑。\\n第七十二万三千零一卷 · 暂列待考")'))

# 4. build() 返回的抬头字段
subs.append((
 '\t\t"archivist": archivist_for(int(st.get("frame_year", 2026))),\n'
 '\t\t"case_no": CASE_NO,\n'
 '\t\t"place": PLACE,\n'
 '\t\t"event": EVENT,',
 '\t\t"archivist": _tr(archivist_for(int(st.get("frame_year", 2026)))),\n'
 '\t\t"case_no": CASE_NO,\n'
 '\t\t"place": _tr(PLACE),\n'
 '\t\t"event": _tr(EVENT),'))

# 5. 变体甲
subs.append((
 '\tout.append("自民国十五年至公元二〇〇一年，本地点历五代，五人涉事。")',
 '\tout.append(_tr("自民国十五年至公元二〇〇一年，本地点历五代，五人涉事。"))'))
subs.append((
 '\tout.append("最早一具：%s。" % _year_label(str(st.get("earliest", ""))))\n'
 '\tout.append("埋尸位置：%s。" % _burial_text(str(st.get("burial", ""))))\n'
 '\tout.append("埋葬人数：%s。未寻获：一（陆文，民国十五年，下游）。" % str(st.get("count", "")))',
 '\tout.append(_tr("最早一具：%s。") % _year_label(str(st.get("earliest", ""))))\n'
 '\tout.append(_tr("埋尸位置：%s。") % _burial_text(str(st.get("burial", ""))))\n'
 '\tout.append(_tr("埋葬人数：%s。未寻获：一（陆文，民国十五年，下游）。") % _tr(str(st.get("count", ""))))'))
subs.append((
 '\t\tout.append("五代之中：起意者%s，动手者%s，算计而未动手者%s，不知情者%s。" % [',
 '\t\tout.append(_tr("五代之中：起意者%s，动手者%s，算计而未动手者%s，不知情者%s。") % ['))
subs.append((
 '\tout.append("一九五一年一起，性质：%s。" % str(st.get("case_1951", "")))\n'
 '\tout.append("死者陆敬之，男，二十四岁。")\n'
 '\tout.append("本地点自民国十六年起向陆家支付款项三十七笔，至四十年止。")\n'
 '\tout.append("")\n'
 '\tout.append("没有人被平反。因为没有人是无辜的。")',
 '\tout.append(_tr("一九五一年一起，性质：%s。") % _tr(str(st.get("case_1951", ""))))\n'
 '\tout.append(_tr("死者陆敬之，男，二十四岁。"))\n'
 '\tout.append(_tr("本地点自民国十六年起向陆家支付款项三十七笔，至四十年止。"))\n'
 '\tout.append("")\n'
 '\tout.append(_tr("没有人被平反。因为没有人是无辜的。"))'))

# 6. 变体乙
subs.append((
 '\tout.append("一九五一年一起，性质：杀人灭口。")\n'
 '\tout.append("死者陆敬之，男，二十四岁。")',
 '\tout.append(_tr("一九五一年一起，性质：杀人灭口。"))\n'
 '\tout.append(_tr("死者陆敬之，男，二十四岁。"))'))

# 7. 变体丙
subs.append((
 '\tout.append("最早一具：%s。" % _year_label(str(st.get("earliest", ""))))\n'
 '\tout.append("埋尸位置：%s。" % _burial_text(str(st.get("burial", ""))))\n'
 '\tvar c := str(st.get("count", ""))\n'
 '\tout.append("埋葬人数：%s。" % (c if not c.is_empty() else "未填"))',
 '\tout.append(_tr("最早一具：%s。") % _year_label(str(st.get("earliest", ""))))\n'
 '\tout.append(_tr("埋尸位置：%s。") % _burial_text(str(st.get("burial", ""))))\n'
 '\tvar c := str(st.get("count", ""))\n'
 '\tout.append(_tr("埋葬人数：%s。") % (_tr(c) if not c.is_empty() else _tr("未填")))'))

# 8. 小工具
subs.append((
 'static func _year_label(year: String) -> String:\n'
 '\tif year.is_empty():\n'
 '\t\treturn "未填"\n'
 '\tif year == UNKNOWN:\n'
 '\t\treturn UNKNOWN\n'
 '\treturn cn_year(year) + "年"',
 'static func _year_label(year: String) -> String:\n'
 '\tif year.is_empty():\n'
 '\t\treturn _tr("未填")\n'
 '\tif year == UNKNOWN:\n'
 '\t\treturn _tr(UNKNOWN)\n'
 '\t# 英文不做干支/汉字纪年转换：直接给数字年份（「1926」），不加「年」。\n'
 '\tif L10nS.l10n_is_en():\n'
 '\t\treturn year\n'
 '\treturn cn_year(year) + "年"'))
subs.append((
 'static func _burial_text(burial: String) -> String:\n'
 '\tif burial.is_empty():\n'
 '\t\treturn "未填"\n'
 '\treturn str(BURIAL_TEXT.get(burial, burial))',
 'static func _burial_text(burial: String) -> String:\n'
 '\tif burial.is_empty():\n'
 '\t\treturn _tr("未填")\n'
 '\treturn _tr(str(BURIAL_TEXT.get(burial, burial)))'))
subs.append((
 'static func _cn(n: int) -> String:\n'
 '\tif n >= 0 and n < CN.size():\n'
 '\t\treturn CN[n]\n'
 '\treturn str(n)',
 'static func _cn(n: int) -> String:\n'
 '\t# 英文里「第三起」用阿拉伯数字更干净，也避免中文数字混进英文正文。\n'
 '\tif L10nS.l10n_is_en():\n'
 '\t\treturn str(n)\n'
 '\tif n >= 0 and n < CN.size():\n'
 '\t\treturn CN[n]\n'
 '\treturn str(n)'))

for a, b in subs:
    if a == b:
        continue
    assert s.count(a) == 1, (s.count(a), a[:50])
    s = s.replace(a, b)

# 插 preload
anchor = "extends RefCounted\n"
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + "const L10nS = preload(\"res://scripts/l10n.gd\")\n", 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ending_report.gd ok")
