import io
p = "lab/_tree_probe2.gd"
s = io.open(p, encoding="utf-8").read()
s = s.replace("\tvar d: Dictionary = tl.current()", "\tvar d = tl.current()")
s = s.replace('\tvar props: Array = d.get("props", [])', '\tvar props: Array = d.get("props", [])')
s = s.replace("\twhile int(tl.index) < 4:\n\t\ttl.step_time(1)", "\tvar guard := 0\n\twhile int(tl.index) < 4 and guard < 12:\n\t\ttl.step_time(1)\n\t\tguard += 1")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched")
