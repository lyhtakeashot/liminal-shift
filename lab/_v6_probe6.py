# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
hs = {h['id']: h for h in json.load(open('_ref/houses/houses_data.json', encoding='utf-8'))}
T = 32
fr = json.load(open('data/frames.json', encoding='utf-8'))
f5 = next(x for x in fr['frames'] if x['id'] == 'a5_2026')
pos = {s['id']: s['pos'] for s in f5['shapes'] if s.get('type') == 'house'}
print('house pos a5:', pos)
for hid in ('empty_e1', 'empty_e2', 'empty_e3', 'shen_a1', 'shen_a5', 'market', 'school', 'toyshop', 'zhou_a4', 'zheng_a4'):
    h = hs[hid]
    lot = h['lot']
    p = pos.get(hid)
    print('\n', hid, 'lot', lot, 'pos', p)
    print('  wings', h['wings'])
    print('  partitions', h.get('partitions'))
    print('  doors', h.get('doors'), 'gate', h.get('gate'))
    if p:
        x0 = p[0] + lot[0] * T
        y0 = p[1] + lot[1] * T
        x1 = p[0] + (lot[2] + 1) * T
        y1 = p[1] + (lot[3] + 1) * T
        print('  lot world bbox px', [x0, y0, x1, y1], 'cell', [x0 // T, y0 // T, (x1 // T) - 1, (y1 // T) - 1])
        print('  shifted +320 bbox', [x0 + 320, y0, x1 + 320, y1], 'cell', [(x0 + 320) // T, y0 // T, (x1 + 320) // T - 1, (y1) // T - 1])