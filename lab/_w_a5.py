# -*- coding: utf-8 -*-
import io, json
d = json.load(io.open("data/frames.json", encoding="utf-8"))
for fr in d["frames"]:
    if fr.get("id") == "a5_2026":
        out = io.open("lab/_a5.txt", "w", encoding="utf-8", newline="\n")
        for h in fr.get("hotspots", []):
            out.write("%s | at=%s | diary=%s\n" % (h.get("title"), h.get("at"), h.get("diary")))
        out.close()
print("ok")
