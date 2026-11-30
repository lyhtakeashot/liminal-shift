# -*- coding: utf-8 -*-
import io
s = io.open("_mdtest/title_check.gd", encoding="utf-8").read()
i = s.find("T1d")
io.open("lab/_title_t1d.txt", "w", encoding="utf-8", newline="\n").write(s[max(0,i-800):i+1800])
print("ok")
