# -*- coding: utf-8 -*-
import io
s = io.open("_mdtest/title_check.gd", encoding="utf-8").read()
i = s.find("grab_focus 落在")
io.open("lab/_title_t1d2.txt", "w", encoding="utf-8", newline="\n").write(s[max(0,i-1500):i+1500])
print("ok")
