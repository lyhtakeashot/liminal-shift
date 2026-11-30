# -*- coding: utf-8 -*-
import io
p = "scripts/diary_view.gd"
s = io.open(p, encoding="utf-8").read()
subs = [
 ('const EvidenceStore = preload("res://scripts/evidence_store.gd")\n',
  'const EvidenceStore = preload("res://scripts/evidence_store.gd")\n'
  '# 语言：走 static 入口（`-s` 单测里 autoload 全局名注册晚于编译）\n'
  'const L10nS = preload("res://scripts/l10n.gd")\n'),
 ('\tleft_page.set_page(_left_title, false, DiaryMarkup.parse(_fake_raw, false))\n'
  '\tif _single:\n'
  '\t\t# 空白页：不灌任何段（DiaryPage 自己会吐一张「1 / 1」的空纸）\n'
  '\t\tright_page.set_page(_right_title, true, [])\n'
  '\telse:\n'
  '\t\tright_page.set_page(_right_title, true, DiaryMarkup.parse(_raw_raw, true))\n',
  '\t# 翻译发生在**渲染前这一步**：原文 `_fake_raw/_raw_raw` 保持中文不动\n'
  '\t# （切回中文要逐字不差地还原），`{{旧|新}}` 标记在 t_block 里原样穿过。\n'
  '\tleft_page.set_page(L10nS.l10n_t(_left_title), false,\n'
  '\t\t\tDiaryMarkup.parse(L10nS.l10n_block(_fake_raw), false))\n'
  '\tif _single:\n'
  '\t\t# 空白页：不灌任何段（DiaryPage 自己会吐一张「1 / 1」的空纸）\n'
  '\t\tright_page.set_page(L10nS.l10n_t(_right_title), true, [])\n'
  '\telse:\n'
  '\t\tright_page.set_page(L10nS.l10n_t(_right_title), true,\n'
  '\t\t\t\tDiaryMarkup.parse(L10nS.l10n_block(_raw_raw), true))\n'),
 ('\tvar w := font.get_string_size(HINT, HORIZONTAL_ALIGNMENT_LEFT, -1, HINT_FS).x\n'
  '\tdraw_string(font, Vector2((size.x - w) * 0.5, size.y - 5.0), HINT,\n',
  '\tvar hint := L10nS.l10n_t(HINT)\n'
  '\tvar w := font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, HINT_FS).x\n'
  '\tdraw_string(font, Vector2((size.x - w) * 0.5, size.y - 5.0), hint,\n'),
]
for a, b in subs:
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("diary_view.gd ok")
