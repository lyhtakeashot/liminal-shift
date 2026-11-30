# -*- coding: utf-8 -*-
import io, json
d = json.load(io.open("data/frames.json", encoding="utf-8"))
out = io.open("lab/_hot_all.txt", "w", encoding="utf-8", newline="\n")
for fr in d["frames"]:
    out.write("== %s  hotspots=%d\n" % (fr.get("id"), len(fr.get("hotspots", []))))
    for h in fr.get("hotspots", []):
        out.write("   %s | keys=%s | diary=%s\n" % (h.get("title"), sorted(h.keys()), h.get("diary")))
out.close()
print("ok")
