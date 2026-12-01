# -*- coding: utf-8 -*-
"""列出所有房子的房间色键 / 房间名，以及 wings 覆盖情况。只读。"""
import json
import collections

d = json.load(open(r"_ref\houses\houses_data.json", encoding="utf-8"))
c = collections.Counter()
for h in d:
    for r in h.get("rooms", []):
        c[r[5] if len(r) > 5 else "?"] += 1
print("== room keys ==")
for k, v in sorted(c.items(), key=lambda x: -x[1]):
    print(k, v)

print("== names by key ==")
bykey = collections.defaultdict(list)
for h in d:
    for r in h.get("rooms", []):
        bykey[r[5] if len(r) > 5 else "?"].append(r[4])
for k in bykey:
    print(k, "=", sorted(set(bykey[k])))

print("== per house: rooms ==")
for h in d:
    print("--", h["id"], "lot", h.get("lot"), "wings", h.get("wings"))
    for r in h.get("rooms", []):
        print("   ", r)