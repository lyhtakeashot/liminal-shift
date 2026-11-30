# -*- coding: utf-8 -*-
import io, re
s = io.open("lab/_l10n_l5.txt", encoding="utf-8", errors="replace").read()
blocks = re.split(r"(?m)^\[(\w+)\]\s*$", s)
out = io.open("lab/_l10n_l5_fail.txt", "w", encoding="utf-8", newline="\n")
for i in range(1, len(blocks), 2):
    name, body = blocks[i], blocks[i + 1]
    if name in ("ending_wire_check", "greybox_check"):
        out.write("===== %s =====\n" % name)
        out.write(body[:6000])
out.close()
print("ok")
