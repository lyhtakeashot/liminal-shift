# -*- coding: utf-8 -*-
import io
p = "_mdtest/l10n_check.gd"
s = io.open(p, encoding="utf-8").read()
a = '''	for table_name in ["MOTIVES", "INTENTS", "CASE_KINDS", "EARLIEST", "BURIAL", "COUNTS", "EXITS"]:
		var arr: Array = EndingStore.get(table_name)
		for i in arr.size():
			out.append(["option %s[%d]" % [table_name, i], String(arr[i]), false])
'''
b = '''	for table_name in ["MOTIVES", "INTENTS", "CASE_KINDS", "EARLIEST", "BURIAL", "COUNTS", "EXITS"]:
		var arr: Array = _option_table(String(table_name))
		for i in arr.size():
			out.append(["option %s[%d]" % [table_name, i], String(arr[i]), false])


## 按名字取 EndingStore 的选项表。
## 不用 `EndingStore.get(name)` —— 那是 Object.get()，静态脚本对象上不给调。
func _option_table(n: String) -> Array:
	match n:
		"MOTIVES":
			return EndingStore.MOTIVES
		"INTENTS":
			return EndingStore.INTENTS
		"CASE_KINDS":
			return EndingStore.CASE_KINDS
		"EARLIEST":
			return EndingStore.EARLIEST
		"BURIAL":
			return EndingStore.BURIAL
		"COUNTS":
			return EndingStore.COUNTS
		"EXITS":
			return EndingStore.EXITS
	return []
'''
assert s.count(a) == 1
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
