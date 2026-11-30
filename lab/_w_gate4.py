# -*- coding: utf-8 -*-
import io
p = "_mdtest/l10n_check.gd"
s = io.open(p, encoding="utf-8").read()

# 空行是段落分隔符，exit_text 在没选出口时本来就返回空 —— 都不是「缺翻译」，别算空值。
a = '''		for i in lines.size():
			out.append(["ending.%s.lines[%d]" % [tag, i], String(lines[i])])'''
b = '''		for i in lines.size():
			var line := String(lines[i])
			if line.strip_edges().is_empty():
				continue
			out.append(["ending.%s.lines[%d]" % [tag, i], line])'''
assert s.count(a) == 1
s = s.replace(a, b)

a = '''		out.append(["ending.%s.exit_text" % tag, String(rep["exit_text"])])'''
b = '''		var exit_text := String(rep["exit_text"])
		if not exit_text.strip_edges().is_empty():
			out.append(["ending.%s.exit_text" % tag, exit_text])'''
assert s.count(a) == 1
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched")
