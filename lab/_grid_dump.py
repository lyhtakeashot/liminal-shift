import json, io, sys

d = json.load(io.open(r'_ref/houses/houses_data.json', encoding='utf-8'))
by = {h['id']: h for h in d}

TILE = 32

def grid_of(data):
    lot = data.get('lot', [0,0,0,0])
    x0,y0,x1,y1 = lot
    interior = set()
    for w in data.get('wings', []):
        wx,wy,ww,wh = w
        for j in range(wy+1, wy+wh-1):
            for i in range(wx+1, wx+ww-1):
                interior.add((i,j))
    def is_wall(i,j):
        if (i,j) in interior: return False
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            if (i+dx,j+dy) in interior: return True
        return False
    part = set()
    for p in data.get('partitions', []):
        px1,py1,px2,py2 = p
        if px1 == px2:
            for j in range(min(py1,py2), max(py1,py2)+1): part.add((px1,j))
        else:
            for i in range(min(px1,px2), max(px1,px2)+1): part.add((i,py1))
    doors = {(int(a[0]),int(a[1])) for a in data.get('doors',[])}
    gate = {(int(a[0]),int(a[1])) for a in data.get('gate',[])}
    rows = []
    for j in range(y0, y1+1):
        row = ''
        for i in range(x0, x1+1):
            c = (i,j)
            if c in gate: ch='G'
            elif c in doors: ch='D'
            elif c in part or is_wall(i,j): ch='#'
            elif c in interior: ch='.'
            else: ch=' '
            row += ch
        rows.append(row)
    return rows, x0, y0

for hid in sys.argv[1:]:
    h = by[hid]
    rows,x0,y0 = grid_of(h)
    print('==', hid, 'lot', h.get('lot'), 'gate', h.get('gate'), 'doors', h.get('doors'))
    # column header (tens)
    tw = len(str(x0+len(rows[0])-1))
    print('    ' + ''.join(str((x0+i)//10%10) for i in range(len(rows[0]))))
    print('    ' + ''.join(str((x0+i)%10) for i in range(len(rows[0]))))
    for j,row in enumerate(rows):
        print('%3d ' % (y0+j) + row)
    print('')