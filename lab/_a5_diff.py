import json, io, sys
sys.path.insert(0, "lab")
from _a5_probe import grid_of
data = json.load(io.open(r'_ref/houses/houses_data.json', encoding='utf-8'))
by = {h['id']: h for h in data}
a4, a5 = by['shen_a4'], by['shen_a5']
g4 = grid_of(a4); g5 = grid_of(a5)
# 1) a4/a5 结构（去掉门/院门后）是否逐格相同
g4s = {c: ('#' if ch in 'DG' else ch) for c, ch in g4.items()}
g5s = {c: ('#' if ch in 'DG' else ch) for c, ch in g5.items()}
diff = [c for c in g4 if g4s[c] != g5s[c]]
print("structural_diff_cells =", len(diff), sorted(diff)[:10])
# 2) a4 的 gate/doors 在 a5 里是什么格
demo5 = {(int(a[0]), int(a[1])) for a in a5.get('demolished', [])}
print("a4 gate cells in a5:", [(c, g5[(c[0], c[1])], "DEMO" if (c[0], c[1]) in demo5 else "") for c in [tuple(x) for x in a4['gate']]])
for d in a4['doors']:
    c = (int(d[0]), int(d[1]))
    print("  door", c, "a5_char=", g5[c], "demo" if c in demo5 else "")
# 3) 关键帧：a5 与 a4 的 demolished 是否同一批
d4 = sorted({(int(a[0]), int(a[1])) for a in a4.get('demolished', [])})
d5 = sorted(demo5)
print("demolished same:", d4 == d5, "n=", len(d4), len(d5))
print("wings same:", a4['wings'] == a5['wings'], "partitions same:", a4.get('partitions') == a5.get('partitions'))
print("furniture count:", len(a4.get('furniture', [])), len(a5.get('furniture', [])))
