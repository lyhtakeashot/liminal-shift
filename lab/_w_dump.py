# -*- coding: utf-8 -*-
import io, json
out = io.open("lab/_l10n_voicefix_src.txt", "w", encoding="utf-8", newline="\n")
d = json.load(io.open("data/frames.json", encoding="utf-8"))
want = ["a2_well_0","a2_well_3","a2_field_1","a3_field_2","a4_site_1","a3_field_0",
        "a2_field_3","a5_road_2","a5_road_3","a4_site_3","a1_bang_2","a3_field_3"]
for fr in d["frames"]:
    for h in fr.get("hearsay", []):
        for i, ln in enumerate(h.get("lines", [])):
            tag = "%s_%d" % (h.get("id", "?"), i)
            if tag in want or any(tag.startswith(w) for w in want):
                out.write("%s | who=%s | %r\n" % (tag, h.get("who"), ln))
out.close()
print(io.open("lab/_l10n_voicefix_src.txt", encoding="utf-8").read())
