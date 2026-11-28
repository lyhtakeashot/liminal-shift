# -*- coding: utf-8 -*-
"""Verify a4 scene change = zheng node moves + global -448 y shift of downstream props, no other semantic change."""
import subprocess, io, re, collections

g = subprocess.run(["git", "show", "HEAD:scenes/world/world_a4_2001.tscn"], capture_output=True).stdout.decode("utf-8")
w = io.open("scenes/world/world_a4_2001.tscn", encoding="utf-8").read()
g = re.sub(r" unique_id=\d+", "", g)
w = re.sub(r" unique_id=\d+", "", w)

def byname(s):
    d, cur = {}, None
    for line in s.splitlines():
        m = re.match(r'\[node name="([^"]+)"', line)
        if m:
            cur = m.group(1)
            d[cur] = [line]
        elif cur:
            d[cur].append(line)
    return d

bg, bw = byname(g), byname(w)
out = []
P = out.append
P("node count HEAD=%d WORK=%d same_names=%s" % (len(bg), len(bw), set(bg) == set(bw)))
changed = [k for k in bg if bg[k] != bw.get(k)]
P("changed nodes=%d" % len(changed))
zf = [k for k in changed if "zheng" in k.lower()]
P("changed nodes with 'zheng' in name=%d" % len(zf))
pats = collections.Counter()
examples = []
for k in changed:
    if "zheng" in k.lower():
        continue
    a = "\n".join(bg[k]); b = "\n".join(bw.get(k, []))
    pa = re.findall(r"position = Vector2\(([^)]+)\)", a)
    pb = re.findall(r"position = Vector2\(([^)]+)\)", b)
    if pa != pb:
        pats["position_diff"] += 1
        if pa and pb and len(pa) == len(pb):
            # check all positions shift by same (dx,dy)
            shifts = set()
            for x, y in zip(pa, pb):
                ax, ay = [float(v) for v in x.split(",")]
                bx, by = [float(v) for v in y.split(",")]
                shifts.add((bx - ax, by - ay))
            pats["shift_" + str(sorted(shifts)[:2])] += 1
    na = re.sub(r"position = Vector2\([^)]+\)", "position = Vector2(X)", a)
    nb = re.sub(r"position = Vector2\([^)]+\)", "position = Vector2(X)", b)
    if na != nb:
        pats["non_position_diff"] += 1
        if len(examples) < 5:
            examples.append((k, na[:200], nb[:200]))
P("non-zheng change patterns: %s" % dict(pats))
for k, a, b in examples:
    P("  EXAMPLE %s" % k)
    P("    HEAD: %s" % a.replace("\n", " | "))
    P("    WORK: %s" % b.replace("\n", " | "))
open("lab/_v6_scene_diff_out.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("OK")
