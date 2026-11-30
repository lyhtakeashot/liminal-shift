# -*- coding: utf-8 -*-
import io
p = "_mdtest/l10n_check.gd"
s = io.open(p, encoding="utf-8").read()
anchor = '## 归档表的四个单选表 + 两个出口'
assert s.count(anchor) == 1
helper = '''## 选项表按名取：`EndingStore.get()` 是实例方法，静态上下文里调不了。
func _option_table(table_name: String) -> Array:
	match table_name:
		"MOTIVES": return EndingStore.MOTIVES
		"INTENTS": return EndingStore.INTENTS
		"CASE_KINDS": return EndingStore.CASE_KINDS
		"EARLIEST": return EndingStore.EARLIEST
		"BURIAL": return EndingStore.BURIAL
		"COUNTS": return EndingStore.COUNTS
		"EXITS": return EndingStore.EXITS
	return []


'''
s = s.replace(anchor, helper + anchor)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("helper re-added")
