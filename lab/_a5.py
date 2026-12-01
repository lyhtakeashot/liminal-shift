import json, io, subprocess
p = r"_ref/houses/houses_data.json"
cur = json.load(io.open(p, encoding="utf-8"))
head_txt = subprocess.check_output(["git", "show", "HEAD:" + p.replace("\\", "/")]).decode("utf-8")
old = json.loads(head_txt)
def h(d):
    hs = d["houses"] if isinstance(d, dict) and "houses" in d else d
    return [x for x in hs if x.get("id") == "shen_a5"][0]
a, b = h(old), h(cur)
print("HEAD doors", a["doors"])
print("WORK doors", b["doors"])
print("added", [x for x in b["doors"] if x not in a["doors"]])
def grid(x):
    interior = set()
    for w in x["wings"]:
        wx, wy, ww, wh = w
        for j in range(wy + 1, wy + wh - 1):
            for i in range(wx + 1, wx + ww - 1):
                interior.add((i, j))
    part = set()
    for pq in x.get("partitions", []):
        px1, py1, px2, py2 = pq
        if px1 == px2:
            for j in range(min(py1, py2), max(py1, py2) + 1):
                part.add((px1, j))
        else:
            for i in range(min(px1, px2), max(px1, px2) + 1):
                part.add((i, py1))
    doors = set((int(q[0]), int(q[1])) for q in x.get("doors", []))
    gate = set((int(q[0]), int(q[1])) for q in x.get("gate", []))
    def is_wall(i, j):
        if (i, j) in interior:
            return False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (i + dx, j + dy) in interior:
                return True
        return False
    def ch(i, j):
        if (i, j) in gate: return "G"
        if (i, j) in doors: return "D"
        if (i, j) in part or is_wall(i, j): return "#"
        if (i, j) in interior: return "."
        return " "
    return ch
ga, gb = grid(a), grid(b)
for c in [(26, 16), (26, 20), (22, 26)]:
    print("cell", c, "HEAD=", ga(*c), "WORK=", gb(*c))
def dump(g):
    print("    x: " + " ".join(str(i % 10) for i in range(20, 35)))
    for j in range(13, 28):
        print("%3d   " % j + " ".join(g(i, j) for i in range(20, 35)))
print("--- HEAD")
dump(ga)
print("--- WORK")
dump(gb)