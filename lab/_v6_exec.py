# -*- coding: utf-8 -*-
"""map v6 exec: verify round-trip, snapshot before, apply zheng_a4.pos, verify after. Writes UTF-8 log files."""
import json, io, copy

PATH = "data/frames.json"
LOG = "lab/_v6_exec_log.txt"
lines = []
def P(s=""):
    lines.append(str(s))

raw = io.open(PATH, encoding="utf-8", newline="").read()
doc = json.loads(raw)
roundtrip = json.dumps(doc, ensure_ascii=False, indent=2)

P("=== STEP A: format drift check ===")
P("len(raw)=%d len(roundtrip)=%d" % (len(raw), len(roundtrip)))
P("raw endswith newline=%r" % raw.endswith("\n"))
P("roundtrip==raw : %s" % (roundtrip == raw))
P("roundtrip+'\\n'==raw : %s" % (roundtrip + "\n" == raw))

# locate target
target = None
for f in doc["frames"]:
    if f["id"] == "a4_2001":
        for s in f["shapes"]:
            if s.get("type") == "house" and s.get("id") == "zheng_a4":
                target = s
                break
assert target is not None, "zheng_a4 not found"
P("before zheng_a4.pos = %r" % (target["pos"],))
assert target["pos"] == [3456, 2304], "unexpected before pos"

# snapshot of everything except zheng_a4.pos
before = copy.deepcopy(doc)

# apply edit
target["pos"] = [3456, 1856]
after_raw = json.dumps(doc, ensure_ascii=False, indent=2)
if raw.endswith("\n"):
    after_raw += "\n"
io.open(PATH, "w", encoding="utf-8", newline="").write(after_raw)

P("=== STEP B: after write ===")
P("after zheng_a4.pos = %r" % (target["pos"],))

# verify reread round-trip
reread = io.open(PATH, encoding="utf-8", newline="").read()
P("reread == written : %s" % (reread == after_raw))
P("reread parse ok   : %s" % (json.loads(reread) == doc))

# save before snapshot for S1-S6 script
io.open("lab/_v6_before.json", "w", encoding="utf-8").write(json.dumps(before, ensure_ascii=False, indent=2))

io.open(LOG, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("OK wrote", LOG)
