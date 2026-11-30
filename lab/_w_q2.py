# -*- coding: utf-8 -*-
import io
src = io.open("scripts/l10n_en.gd", encoding="utf-8").read().split("\n")
out = io.open("lab/_q2.txt", "w", encoding="utf-8", newline="\n")
for i, ln in enumerate(src):
    if any(t in ln for t in ["五代之中", "埋葬人数", "封皮", "县煤建", "未寻获"]):
        out.write("%d: %s\n" % (i + 1, ln))
        if not ln.rstrip().endswith(","):
            out.write("%d: %s\n" % (i + 2, src[i + 1]))
out.close()
print("ok")
