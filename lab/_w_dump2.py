# -*- coding: utf-8 -*-
import io, json
d = json.load(io.open("data/frames.json", encoding="utf-8"))
out = io.open("lab/_l10n_hearsay_all.txt", "w", encoding="utf-8", newline="\n")
for fr in d["frames"]:
    for h in fr.get("hearsay", []):
        out.write("== frame=%s scene=%s who=%s keys=%s\n" % (fr.get("id"), h.get("scene"), h.get("who"), sorted(h.keys())))
        for i, ln in enumerate(h.get("lines", [])):
            out.write("   [%d] %r\n" % (i, ln))
out.close()
print("ok")
