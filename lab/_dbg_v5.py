import io, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location('v5', os.path.join(os.path.dirname(os.path.abspath(__file__)), '_a13_road_v5.py'))
v5 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v5)

data, raw = v5.load_json(v5.FRAMES_PATH)
houses = v5.houses_index()
fr = v5.frame_by_id(data, 'a2_1951')
pos = v5.house_pos_cell(fr, 'shen_a2')
h = houses['shen_a2']
print('gate', v5.gate_cell_of(h, pos), 'lot', v5.lot_cell_of(h, pos))
for sp in v5.SPEC:
    if sp['fid'] != 'a2_1951':
        continue
    s = dict(sp)
    s['gate_cell'] = v5.gate_cell_of(houses[s['house']], v5.house_pos_cell(fr, s['house']))
    blocks, cells = v5.build_branch(s, None)
    print('---', s['key'], 'blocks=', len(blocks))
    bycol = {}
    for (c, y) in blocks:
        bycol.setdefault(c, []).append(y)
    for c in sorted(bycol):
        print('   col %3d  y=%s' % (c, sorted(bycol[c])))
    print('   y=45 cols:', sorted(c for (c, y) in blocks if y == 45))

# 主路带里的“非链”块（v4 支路残留）
for fid in v5.ROAD_FRAMES:
    fr = v5.frame_by_id(data, fid)
    bycol = {}
    for s in fr['shapes']:
        if v5.is_main_block(s):
            c, y = v5.cell_of_rect(s['rect'])
            bycol.setdefault(c, []).append(y)
    multi = {c: v for c, v in bycol.items() if len(v) > 1}
    print(fid, 'band cols =', len(bycol), 'multi =', multi)