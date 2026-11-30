import json, io, sys
sys.path.insert(0, "lab")
from _a5_probe import grid_of
data = json.load(io.open(r'_ref/houses/houses_data.json', encoding='utf-8'))
by = {h['id']: h for h in data}
a5 = by['shen_a5']
g = grid_of(a5)
x0, y0, x1, y1 = a5['lot']
print("   " + "".join(str(i % 10) for i in range(x0, x1 + 1)))
for j in range(y0, y1 + 1):
    print("%2d " % j + "".join(g[(i, j)] for i in range(x0, x1 + 1)))
