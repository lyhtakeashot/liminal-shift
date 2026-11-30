# -*- coding: utf-8 -*-
import io, json
d = json.load(io.open("_ref/houses/houses_data.json", encoding="utf-8"))
out = ["top: %s" % (list(d.keys()) if isinstance(d, dict) else type(d).__name__)]
hs = d["houses"] if isinstance(d, dict) and "houses" in d else d
if isinstance(hs, dict):
    for k in list(hs.keys())[:3]:
        out.append("%s -> keys %s" % (k, list(hs[k].keys())))
    out.append("ids: %s" % ", ".join(hs.keys()))
    for k, v in hs.items():
        out.append("%s | name=%s | furn=%d" % (k, v.get("name"), len(v.get("furniture", []))))
elif isinstance(hs, list):
    out.append("list of %d" % len(hs))
    for v in hs:
        out.append("%s | name=%s | furn=%d" % (v.get("id"), v.get("name"), len(v.get("furniture", []))))
io.open("lab/_l10n_hstruct.txt", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("ok")
