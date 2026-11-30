# -*- coding: utf-8 -*-
import io, json
d = json.load(io.open("data/frames.json", encoding="utf-8"))
out = []
out.append("top keys: %s" % list(d.keys()))
for i, fr in enumerate(d.get("frames", [])):
    out.append("frame[%d] id=%s keys=%s" % (i, fr.get("id"), list(fr.keys())))
    hs = fr.get("hotspots", [])
    if hs:
        out.append("   hotspots=%d  item keys=%s" % (len(hs), list(hs[0].keys())))
    hh = fr.get("hearsay", [])
    if hh:
        out.append("   hearsay=%d  item keys=%s lines=%d" % (len(hh), list(hh[0].keys()), len(hh[0].get("lines", []))))
    for h in hs:
        out.append("     - %s | %s" % (h.get("title"), (h.get("text") or "")[:30]))
io.open("lab/_l10n_struct.txt", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("ok")
