import json, io, collections

TILE = 32
R = 11.0
INSET = 4.0
W, H = 4800, 3600

data = json.load(io.open(r'_ref/houses/houses_data.json', encoding='utf-8'))
by = {h['id']: h for h in data}
frames = json.load(io.open(r'data/frames.json', encoding='utf-8'))


def grid_of(d):
    lot = d['lot']; x0, y0, x1, y1 = lot
    interior = set()
    for w in d.get('wings', []):
        wx, wy, ww, wh = w
        for j in range(wy+1, wy+wh-1):
            for i in range(wx+1, wx+ww-1):
                interior.add((i, j))
    def is_wall(i, j):
        if (i, j) in interior: return False
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            if (i+dx, j+dy) in interior: return True
        return False
    part = set()
    for p in d.get('partitions', []):
        px1, py1, px2, py2 = p
        if px1 == px2:
            for j in range(min(py1,py2), max(py1,py2)+1): part.add((px1,j))
        else:
            for i in range(min(px1,px2), max(px1,px2)+1): part.add((i,py1))
    doors = {(int(a[0]), int(a[1])) for a in d.get('doors', [])}
    gate = {(int(a[0]), int(a[1])) for a in d.get('gate', [])}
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


def rects_of_house(d, pos):
    lot = d['lot']; x0, y0 = lot[0], lot[1]
    g = grid_of(d)
    demo = {(int(a[0]), int(a[1])) for a in d.get('demolished', [])}
    walls = []
    for c, ch in g.items():
        if ch == '#' and c not in demo:
            walls.append((pos[0] + c[0]*TILE, pos[1] + c[1]*TILE, TILE, TILE))
    furn = []
    for f in d.get('furniture', []):
        if 'hidden_until' in f:
            continue  # evidence not collected in headless
        r = f['rect']
        furn.append((pos[0] + r[0]*TILE, pos[1] + r[1]*TILE, r[2]*TILE, r[3]*TILE, f.get('short', f.get('name',''))))
    return g, walls, furn, demo


def lot_rect(d, pos):
    lot = d['lot']
    return (pos[0], pos[1], (lot[2]-lot[0]+1)*TILE, (lot[3]-lot[1]+1)*TILE)


def inter(a, b):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    return ax < bx+bw and bx < ax+aw and ay < by+bh and by < ay+ah


def in_world(x, y):
    return x >= R and y >= R and x <= W-R and y <= H-R


def run_frame(fi):
    f = frames['frames'][fi]
    print('=== frame', f['id'])
    houses = []
    allwalls = []
    for s in f['shapes']:
        if s.get('type') != 'house': continue
        hid = s['id']; hd = by[hid]; pos = s['pos']
        g, walls, furn, demo = rects_of_house(hd, pos)
        houses.append(dict(id=hid, d=hd, pos=pos, g=g, walls=walls, furn=furn, lot=lot_rect(hd, pos)))
        allwalls += walls
    for hs in houses:
        hid = hs['id']; pos = hs['pos']; g = hs['g']
        walls = hs['walls']; furn = hs['furn']; lot = hs['lot']
        def free(cx, cy):
            if not in_world(cx, cy): return False
            probe = (cx-R, cy-R, 2*R, 2*R)
            for w in walls:
                if inter(probe, w): return False
            if lot[0] <= cx < lot[0]+lot[2] and lot[1] <= cy < lot[1]+lot[3]:
                for fr in furn:
                    fr2 = (fr[0]+INSET, fr[1]+INSET, fr[2]-2*INSET, fr[3]-2*INSET)
                    if inter(probe, fr2): return False
            return True
        def cw(i, j):
            return (pos[0] + i*TILE + TILE/2, pos[1] + j*TILE + TILE/2)
        lotc = hs['d']['lot']
        x0, y0, x1, y1 = lotc
        # BFS over cells from ring outside lot
        starts = []
        for i in range(x0-1, x1+2):
            for j in range(y0-1, y1+2):
                if x0 <= i <= x1 and y0 <= j <= y1: continue
                cx, cy = cw(i, j)
                if free(cx, cy): starts.append((i, j))
        seen = set(starts)
        q = collections.deque(starts)
        while q:
            i, j = q.popleft()
            for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
                n = (i+di, j+dj)
                if n in seen: continue
                nn = (n[0], n[1])
                cx, cy = cw(*nn)
                if not free(cx, cy): continue
                seen.add(nn); q.append(nn)
        gates = [c for c, ch in g.items() if ch == 'G']
        doors = [c for c, ch in g.items() if ch == 'D']
        inter_cells = [c for c, ch in g.items() if ch == '.']
        g_hit = [c for c in gates if c in seen]
        d_hit = [c for c in doors if c in seen]
        i_hit = [c for c in inter_cells if c in seen]
        print('  %-10s gates=%s hit=%s | doors=%d hit=%d | interior=%d hit=%d | starts=%d' % (
            hid, gates, g_hit, len(doors), len(d_hit), len(inter_cells), len(i_hit), len(starts)))
        if (gates and len(g_hit) != len(gates)) or len(d_hit) == 0 or len(i_hit) == 0:
            # find nearest blocked boundary
            print('    ** FAIL  interior_sample=%s' % sorted(inter_cells)[:3])

for fi in range(5):
    run_frame(fi)