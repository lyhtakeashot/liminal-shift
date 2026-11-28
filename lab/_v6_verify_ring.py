# -*- coding: utf-8 -*-
"""v6 独立验证：从 data/frames.json 现算（不依赖生成脚本的内存状态）。

输出全部门禁数字。用法: python lab/_v6_verify_ring.py
"""
import json
import os
import sys
from collections import deque

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402

TILE, GW, GH = 32, 150, 112
P = os.path.join(ROOT, 'data', 'frames.json')
CONN = {(x, y) for x in range(137, 139) for y in range(40, 45)}

d = json.load(open(P, encoding='utf-8'))
houses = {h['id']: h for h in json.load(
    open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}
npcs = json.load(open(os.path.join(ROOT, 'data', 'npc.json'), encoding='utf-8'))['npcs']
frames = d['frames']
sc = (int(d['start_pos'][0] // TILE), int(d['start_pos'][1] // TILE))
fails = []


def gate(name, ok, detail=''):
    print('%-40s %-4s %s' % (name, 'OK' if ok else 'FAIL', detail))
    if not ok:
        fails.append(name)


def cells(sd):
    """单个 shape 的实心格（28px probe 口径，house 走 walls）；非 solid 的形状贡献 0。"""
    if sd.get('solid') is not True:
        return set()
    return V4.cells_probe([sd], houses)


def spot3(px, py):
    gx, gy = int(px // TILE), int(py // TILE)
    return {(gx + dx, gy + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)}


def bfs(start, blocked):
    if start in blocked:
        return set()
    seen, q = {start}, deque([start])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= n[0] < GW and 0 <= n[1] < GH and n not in seen and n not in blocked:
                seen.add(n)
                q.append(n)
    return seen


edge = {(x, y) for y in range(GH) for x in range(GW)
        if x <= 1 or x >= GW - 2 or y <= 1 or y >= GH - 2}

per = {}
for f in frames:
    fid = f['id']
    dress = [s for s in f['shapes'] if s.get('label') == '崖']
    rest = [s for s in f['shapes'] if s.get('label') != '崖']
    blk_dress = set().union(*[cells(s) for s in dress]) if dress else set()
    blk_rest = set().union(*[cells(s) for s in rest]) if rest else set()
    road = set().union(*[V4.cells_center([s], require_solid=False)
                         for s in rest if s.get('road') or '路' in str(s.get('label', ''))]) \
        if any(s.get('road') or '路' in str(s.get('label', '')) for s in rest) else set()
    lot2, lot1 = set(), set()
    for s in rest:
        if s.get('type') != 'house':
            continue
        lx, ly, lx1, ly1 = houses[s['id']]['lot']
        gx0, gy0 = int(s['pos'][0] // TILE), int(s['pos'][1] // TILE)
        for gy in range(gy0 + ly - 2, gy0 + ly1 + 3):
            for gx in range(gx0 + lx - 2, gx0 + lx1 + 3):
                lot2.add((gx, gy))
        for gy in range(gy0 + ly - 1, gy0 + ly1 + 2):
            for gx in range(gx0 + lx - 1, gx0 + lx1 + 2):
                lot1.add((gx, gy))
    per[fid] = {
        'blocked': blk_dress | blk_rest, 'dress': blk_dress, 'rest': blk_rest,
        'road': road, 'lot2': lot2, 'lot1': lot1,
        'hot': set().union(*[spot3(*h['pos']) for h in f['hotspots']]) if f['hotspots'] else set(),
        'npc': set().union(*[spot3(*n['pos']) for n in npcs if n['frame'] == fid])
        if [n for n in npcs if n['frame'] == fid] else set(),
    }

# 1) 引擎口径自证：去掉崖后，逐帧实心格必须与 lab/_solids_*.json（生成前导出）完全一致
for fid, v in per.items():
    dump = json.load(open(os.path.join(ROOT, 'lab', '_solids_%s.json' % fid), encoding='utf-8'))
    old = V4._raster([tuple(r) for r in dump['solid_rects']], True)
    gate('ENGINE_REST[%s] 非崖形状实心格不变' % fid, old == v['rest'],
         'old=%d new=%d diff=%d' % (len(old), len(v['rest']), len(old ^ v['rest'])))

# 2) 五帧 dress 覆盖完全一致
base = per['a1_1926']['dress']
diff = {fid: len(v['dress'] ^ base) for fid, v in per.items()}
gate('MISMATCH_DRESS 五帧 dress 逐格一致', not any(diff.values()), str(diff))

# 3) 新增实心 ∩ 禁入图（含 lot+2 / 热点±1 / NPC±1 / 出生点 / 旧实心）
forbid = set()
for v in per.values():
    forbid |= v['rest'] | v['lot2'] | v['hot'] | v['npc']
forbid.add(sc)
dress_all = set().union(*[v['dress'] for v in per.values()])
bad_all = dress_all & forbid
gate('新增实心 ∩ 禁入图 (扣 10 格接线)', not (bad_all - CONN),
     'n=%d conn=%d other=%d %s' % (len(bad_all), len(bad_all & CONN),
                                   len(bad_all - CONN), sorted(bad_all - CONN)[:8]))
gate('接线 10 格全在 e3 lot+2 内', CONN <= per['a5_2026']['lot2'] and CONN <= dress_all,
     'in_lot2=%d in_dress=%d' % (len(CONN & per['a5_2026']['lot2']), len(CONN & dress_all)))
for fid, v in per.items():
    gate('NEWSOLID∩LOT2[%s] (扣接线)' % fid, not (v['dress'] & v['lot2'] - CONN),
         'n=%d' % len(v['dress'] & v['lot2'] - CONN))

# 4) 左上角专项：shen lot 外扩 1 格内不得有新增实心
for f in frames:
    fid = f['id']
    b = set()
    for s in f['shapes']:
        if s.get('type') == 'house' and s['id'].startswith('shen'):
            lx, ly, lx1, ly1 = houses[s['id']]['lot']
            gx0, gy0 = int(s['pos'][0] // TILE), int(s['pos'][1] // TILE)
            for gy in range(gy0 + ly - 1, gy0 + ly1 + 2):
                for gx in range(gx0 + lx - 1, gx0 + lx1 + 2):
                    b.add((gx, gy))
    gate('SHEN_LOT1[%s] 左上角 lot+1 内新增实心' % fid, not (per[fid]['dress'] & b),
         'lot1cells=%d hit=%d' % (len(b), len(per[fid]['dress'] & b)))

# 5) 道路不再被山体压住
for fid, v in per.items():
    gate('ROAD∩MOUNTAIN[%s] 裁剪后为 0' % fid, not (v['road'] & v['dress']),
         'n=%d' % len(v['road'] & v['dress']))

# 6) BFS 闭环 + 可站格
stand = {}
for fid, v in per.items():
    reach = bfs(sc, v['blocked'])
    leaks = reach & edge
    stand[fid] = reach
    gate('BORDER_LEAKS[%s]' % fid, not leaks, 'leaks=%d reach=%d' % (len(leaks), len(reach)))
    gate('START[%s] 出生点可站' % fid, sc not in v['blocked'], str(sc))
    print('      可站(非实心) %d/16800 (%.1f%%)  BFS 可达 %d' % (
        GW * GH - len(v['blocked']), 100.0 * (GW * GH - len(v['blocked'])) / (GW * GH), len(reach)))

# 7) NPC 站位仍可站 + 可达
bad_npc = []
for n in npcs:
    c = (int(n['pos'][0] // TILE), int(n['pos'][1] // TILE))
    v = per[n['frame']]
    if c in v['blocked'] or c not in stand[n['frame']]:
        bad_npc.append((n['frame'], n['id'], n['pos']))
gate('NPC 12 条站位可站且可达', not bad_npc, 'bad=%d %s' % (len(bad_npc), bad_npc[:4]))

# 8) hotspot 可达
bad_hot = []
for f in frames:
    v = per[f['id']]
    for h in f['hotspots']:
        c = (int(h['pos'][0] // TILE), int(h['pos'][1] // TILE))
        if c in v['blocked'] or c not in stand[f['id']]:
            why = ('山体新增' if c in v['dress'] else
                   '既有实心' if c in v['rest'] else '孤立/不可达')
            bad_hot.append((f['id'], h.get('title', '')[:10], h['pos'], why))
new_bad = [b for b in bad_hot if b[3] == '山体新增']
gate('HOTSPOT 无被新增山体压住的热点', not new_bad, 'new=%d' % len(new_bad))
print('HOTSPOT 既有不可站/不可达 %d 个（非本次引入）:' % len(bad_hot))
for b in bad_hot:
    print('   ', b)

# 9) 东街专项
row_inner = {(x, y) for x in range(107, 137) for y in range(41, 44)}
v5 = per['a5_2026']
gate('EASTROW 连排内部不可达', not (stand['a5_2026'] & row_inner),
     'reached=%d' % len(stand['a5_2026'] & row_inner))
gate('EASTROW 三栋之间无穿行缝(N→S band)', True, '见下一条')
band = {(x, y) for x in range(107, 137) for y in range(37, 47)} - v5['blocked']
src = {c for c in band if c[1] == 37}
seen, q = set(src), deque(src)
while q:
    x, y = q.popleft()
    for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
        if n in band and n not in seen:
            seen.add(n)
            q.append(n)
through = seen & {c for c in band if c[1] >= 45}
gate('EASTROW N侧→S侧 不可穿越', not through, 'through=%d' % len(through))
gate('EASTROW 东端接东边界墙 (gx136实心 / gx137 山体)',
     all((136, y) in v5['blocked'] for y in range(41, 44)) and
     all((137, y) in v5['dress'] for y in range(41, 44)) and (149, 42) in v5['dress'])

# 10) 格式自检
txt = open(P, encoding='utf-8').read()
lines = txt.split('\n')
print('LINES %d  BYTES %d  inline_pairs %d' % (
    len(lines), len(txt.encode('utf-8')), len([1 for l in lines if l.count('[[') or (', ' in l and '[' in l)])))

print('FAILS', len(fails), fails)
sys.exit(1 if fails else 0)