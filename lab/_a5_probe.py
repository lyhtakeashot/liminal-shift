import json, io, collections, sys

TILE = 32
R = 11.0
INSET = 4.0
W, H = 4800, 3600


def grid_of(d, extra_doors=None, extra_gate=None):
    lot = d['lot']; x0, y0, x1, y1 = lot
    interior = set()
    for w in d.get('wings', []):
        wx, wy, ww, wh = w
        for j in range(wy+1, wy+wh-1):
            for i in range(wx+1, wx+ww-1):
                interior.add((i, j))

    def is_wall(i, j):
        if (i, j) in interior: return False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (i+dx, j+dy) in interior: return True
        return False
    part = set()
    for p in d.get('partitions', []):
        px1, py1, px2, py2 = p
        if px1 == px2:
            for j in range(min(py1, py2), max(py1, py2)+1): part.add((px1, j))
        else:
            for i in range(min(px1, px2), max(px1, px2)+1): part.add((i, py1))
    doors = {(int(a[0]), int(a[1])) for a in d.get('doors', [])}
    gate = {(int(a[0]), int(a[1])) for a in d.get('gate', [])}
    if extra_doors: doors |= {tuple(c) for c in extra_doors}
    if extra_gate: gate |= {tuple(c) for c in extra_gate}
    g = {}
    for j in range(y0, y1+1):
        for i in range(x0, x1+1):
            c = (i, j)
            if c in gate: ch = 'G'
            elif c in doors: ch = 'D'
            elif c in part or is_wall(i, j): ch = '#'
            elif c in interior: ch = '.'
            else: ch = ' '
            g[c] = ch
    return g


def test(hid, extra_doors=None, extra_gate=None, pos=(0, 0), verbose=False):
    data = json.load(io.open(r'_ref/houses/houses_data.json', encoding='utf-8'))
    d = [h for h in data if h['id'] == hid][0]
    g = grid_of(d, extra_doors, extra_gate)
    demo = {(int(a[0]), int(a[1])) for a in d.get('demolished', [])}
    walls = [(pos[0] + c[0]*TILE, pos[1] + c[1]*TILE, TILE, TILE)
             for c, ch in g.items() if ch == '#' and c not in demo]
    furn = []
    for f in d.get('furniture', []):
        if 'hidden_until' in f: continue
        r = f['rect']
        furn.append((pos[0] + r[0]*TILE, pos[1] + r[1]*TILE, r[2]*TILE, r[3]*TILE, f.get('short', f.get('name', ''))))
    lot = d['lot']

    def inter(a, b):
        ax, ay, aw, ah = a; bx, by, bw, bh = b
        return ax < bx+bw and bx < ax+aw and ay < by+bh and by < ay+ah

    def cw(i, j):
        return (pos[0] + i*TILE + TILE/2, pos[1] + j*TILE + TILE/2)

    def free(i, j):
        cx, cy = cw(i, j)
        if cx < R or cy < R or cx > W-R or cy > H-R: return False
        probe = (cx-R, cy-R, 2*R, 2*R)
        for w in walls:
            if inter(probe, w): return False
        if lot[0] <= i <= lot[2] and lot[1] <= j <= lot[3]:
            for fr in furn:
                if inter(probe, (fr[0]+INSET, fr[1]+INSET, fr[2]-2*INSET, fr[3]-2*INSET)):
                    return False
        return True

    x0, y0, x1, y1 = lot
    starts = [(i, j) for i in range(x0-1, x1+2) for j in range(y0-1, y1+2)
              if not (x0 <= i <= x1 and y0 <= j <= y1) and free(i, j)]
    seen = set(starts); q = collections.deque(starts)
    while q:
        i, j = q.popleft()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (i+di, j+dj)
            if n in seen: continue
            if not free(*n): continue
            seen.add(n); q.append(n)
    dots = [c for c, ch in g.items() if ch == '.']
    dhit = [c for c in dots if c in seen]
    gates = [c for c, ch in g.items() if ch == 'G']
    dcs = [c for c, ch in g.items() if ch == 'D']
    res = dict(gate_hit=sum(1 for c in gates if c in seen), gates=len(gates),
               doors=len(dcs), door_hit=sum(1 for c in dcs if c in seen),
               dots=len(dots), dot_hit=len(dhit), reach=len(seen))
    return res, g, seen, dots


if __name__ == '__main__':
    a4, *_ = test('shen_a4', pos=(12, 13))
    print('shen_a4 baseline      ', a4)
    a5, *_ = test('shen_a5', pos=(12, 13))
    print('shen_a5 as-is         ', a5)
    a5g, *_ = test('shen_a5', pos=(12, 13), extra_gate=[(29, 33)])
    print('shen_a5 +gate(29,33)  ', a5g)
    a5gd, *_ = test('shen_a5', pos=(12, 13), extra_gate=[(29, 33)], extra_doors=[(26, 24)])
    print('shen_a5 +gate+d(26,24)', a5gd)
    a4doors = [[14, 10], [22, 10], [10, 12], [26, 12], [10, 16], [10, 20], [26, 16], [26, 20], [10, 24], [26, 24], [14, 26], [22, 26]]
    a5full, *_ = test('shen_a5', pos=(12, 13), extra_gate=[(29, 33)], extra_doors=a4doors)
    print('shen_a5 +gate+a4doors ', a5full)