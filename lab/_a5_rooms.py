import json, io, sys
sys.path.insert(0, "lab")
from _a5_probe import test
data = json.load(io.open(r'_ref/houses/houses_data.json', encoding='utf-8'))
by = {h['id']: h for h in data}
a5 = by['shen_a5']
a4doors = [[14,10],[22,10],[10,12],[26,12],[10,16],[10,20],[26,16],[26,20],[10,24],[26,24],[14,26],[22,26]]
rooms = a5['rooms']
print("rooms:", [(r[4], r[0], r[1], r[2], r[3]) for r in rooms])

def report(tag, extra_doors, extra_gate):
    res, g, seen, dots = test('shen_a5', pos=(12,13), extra_doors=extra_doors, extra_gate=extra_gate)
    hit_rooms = []
    for r in rooms:
        rx0, ry0, rx1, ry1 = r[0], r[1], r[2], r[3]
        n = 0; m = 0
        for j in range(ry0, ry1+1):
            for i in range(rx0, rx1+1):
                c = (i, j)
                if c in seen: n += 1
                m += 1
    # 院子空地 ' ' 的可达数
    court = [(i, j) for (i, j), ch in g.items() if ch == ' ' and (i, j) in seen]
    print("%-22s reach=%d dots=%d court_space_reach=%d" % (tag, res['reach'], res['dot_hit'], len(court)))
    for r in rooms:
        rx0, ry0, rx1, ry1 = r[0], r[1], r[2], r[3]
        n = sum(1 for j in range(ry0, ry1+1) for i in range(rx0, rx1+1) if (i, j) in seen)
        tot = (rx1-rx0+1)*(ry1-ry0+1)
        hit_rooms.append("%s %d/%d" % (r[4], n, tot))
    print("   ", " | ".join(hit_rooms))

report("a4(全部门)", a4doors, [[29,33]])
report("gate+(26,24)", [[26,24]], [[29,33]])
report("gate only", [], [[29,33]])
