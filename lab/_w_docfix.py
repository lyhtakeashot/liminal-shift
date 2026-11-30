# -*- coding: utf-8 -*-
import io, re
src = io.open("lab/_w_doc.py", encoding="utf-8").read()
# 用 replace 而不是 % 格式化：文档里全是 %s/%d 字面量
src = src.replace('body = doc % ("\\n".join(gate_lines), suite_tbl)',
                  'body = doc.replace("@@GATE@@", "\\n".join(gate_lines)).replace("@@SUITES@@", suite_tbl)')
src = src.replace("GET_CONTENT_FILTER: PASS|FAIL|L10N_CHECK\n%s", "GET_CONTENT_FILTER: PASS|FAIL|L10N_CHECK\n@@GATE@@")
src = src.replace("|---|---|\n%s", "|---|---|\n@@SUITES@@")
io.open("lab/_w_doc.py", "w", encoding="utf-8", newline="\n").write(src)
print("%s" in src.split("body = doc")[1][:120])
