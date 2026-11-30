# -*- coding: utf-8 -*-
import io
s = io.open("_mdtest/l10n_check.gd", encoding="utf-8").read()
i = s.find("func _l5(")
io.open("lab/_l5_code.txt", "w", encoding="utf-8", newline="\n").write(s[i:i+2400])
print("ok")
