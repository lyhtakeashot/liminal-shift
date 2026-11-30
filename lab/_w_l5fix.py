# -*- coding: utf-8 -*-
import io
p = "_mdtest/l10n_check.gd"
s = io.open(p, encoding="utf-8").read()

# cmd 的 >> 写的是 CRLF，段头行会带尾巴 \r —— 先 strip 再判
a = '''		var line := String(ln)
		if line.begins_with("[") and line.ends_with("]") and line.length() > 2:
			cur = line.substr(1, line.length() - 2)
			blocks[cur] = ""'''
b = '''		var line := String(ln).strip_edges()
		if line.begins_with("[") and line.ends_with("]") and line.length() > 2:
			cur = line.substr(1, line.length() - 2)
			blocks[cur] = ""'''
assert s.count(a) == 1
s = s.replace(a, b)

# greybox 的基线是 REACH_MAP 里的 JSON，不是 k=v
a = '''	_ok(txt.contains("standable=9665"), "L5c 几何基线 standable=9665 未变")
	_ok(txt.contains("to_a5=8177"), "L5d 几何基线 to_a5=8177 未变")
	_ok(txt.contains("blocked_at_step=[145,155,793,395]"),
		"L5e 几何基线 blocked_at_step=[145,155,793,395] 未变")'''
b = '''	# greybox 打的是 JSON 形式的 REACH_MAP，别按 k=v 找
	_ok(txt.contains("\\"standable\\": 9665"), "L5c 几何基线 standable=9665 未变")
	_ok(txt.contains("\\"to_a5\\": 8177"), "L5d 几何基线 to_a5=8177 未变")
	_ok(txt.contains("\\"blocked_at_step\\": [145, 155, 793, 395]"),
		"L5e 几何基线 blocked_at_step=[145,155,793,395] 未变")'''
assert s.count(a) == 1
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched")
