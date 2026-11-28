# -*- coding: utf-8 -*-
"""v7 门禁：东街三个院子（院墙 + 钉死院门）。

与 v6 的关系：v6 的 `lab/_v6_verify_ring.py` 只把 `label=="崖"` 当「新增实心」，
所以院子（label 院墙/院门）会从它的 G3/G4/热点检查里**静默溜过去**。这份脚本
补的就是这个洞：把院子自己的格子当「新增实心」重跑同一批禁入图，并加三条
院子专属的形状/可达性断言。口径（28px probe 实心 + cell 中心判路）与 v6 完全一致。

用法: python lab/_v7_verify.py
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
YARD_X = [106, 117, 128]
YARD_W = 9
Y_TOP, Y_BOT = 40, 45
GATE_OFF = 4
GATE_FRONT = [(3536, 1504), (3888, 1504), (4240, 1504)]

d = json.load(open(P, encoding='utf-8'))
houses = {h['id']: h for h in json.load(
    open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}
npcs = json.load(open(os.path.join(ROOT, 'data', 'npc.json'), encoding='utf-8'))['npcs']
frames = d['frames']
fby = {f['id']: [h for h in f['hotspots'] if str(h['title']).startswith('院门')]
       for f in frames}
sc = (int(d['start_pos'][0] // TILE), int(d['start_pos'][1] // TILE))
fails = []


def gate(name, ok, detail=''):
    print('%-42s %-4s %s' % (name, 'OK' if ok else 'FAIL', detail))
    if not ok:
        fails.append(name)


def cells(sd):
    """单个 shape 的实心格（28px probe 口径，house 走 walls）。"""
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


def yard_cells(sd):
    r = sd['rect']
    return {(int(r[0] // TILE) + i, int(r[1] // TILE))
            for i in range(int(r[2] // TILE))}


edge = {(x, y) for y in range(GH) for x in range(GW)
        if x <= 1 or x >= GW - 2 or y <= 1 or y >= GH - 2}

per = {}
for f in frames:
    fid = f['id']
    dress = [s for s in f['shapes'] if s.get('label') == '崖']
    yard = [s for s in f['shapes'] if s.get('label') in ('院墙', '院门')]
    rest = [s for s in f['shapes'] if s.get('label') not in ('崖', '院墙', '院门')]
    blk_dress = set().union(*[cells(s) for s in dress]) if dress else set()
    blk_yard = set().union(*[cells(s) for s in yard]) if yard else set()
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
        'yard': yard, 'blocked': blk_dress | blk_yard | blk_rest,
        'dress': blk_dress, 'yard': blk_yard, 'rest': blk_rest, 'road': road,
        'lot2': lot2, 'lot1': lot1,
        'hot': set().union(*[spot3(*h['pos']) for h in f['hotspots']]) if f['hotspots'] else set(),
        'npc': set().union(*[spot3(*n['pos']) for n in npcs if n['frame'] == fid])
        if [n for n in npcs if n['frame'] == fid] else set(),
    }

# 0) 形状自检：五帧都得是 8 段院墙 + 3 个院门，且 house 里没有 empty_e*
for f in frames:
    fid = f['id']
    yard = [s for s in f['shapes'] if s.get('label') in ('院墙', '院门')]
    walls = [s for s in yard if s['label'] == '院墙']
    gates = [s for s in yard if s['label'] == '院门']
    ids = [s.get('id') for s in f['shapes'] if s.get('type') == 'house']
    gate('SHAPE[%s] 8 院墙 + 3 院门' % fid, len(walls) == 8 and len(gates) == 3,
         'walls=%d gates=%d' % (len(walls), len(gates)))
    gate('SHAPE[%s] 无 empty_e* 残余' % fid,
         not [i for i in ids if str(i).startswith('empty_e')], str(ids)[:60])
    gate('SHAPE[%s] 院墙/院门全 solid' % fid,
         all(s.get('solid') is True for s in yard), '')

# 1) 引擎口径自证：非崖形状实心格必须与 lab/_solids_*.json 完全一致
for fid, v in per.items():
    p = os.path.join(ROOT, 'lab', '_solids_%s.json' % fid)
    if not os.path.exists(p):
        gate('ENGINE_REST[%s]' % fid, False, '缺 %s' % p)
        continue
    dump = json.load(open(p, encoding='utf-8'))
    old = V4._raster([tuple(r) for r in dump['solid_rects']], True)
    # dump 里的 rect 已含院子（院子就在 frames.json 里）⇒ 两边都要含院子
    gate('ENGINE_REST[%s] 非崖形状实心格一致' % fid,
         old == (v['rest'] | v['yard']),
         'old=%d new=%d diff=%d' % (len(old), len(v['rest'] | v['yard']),
                                    len(old ^ (v['rest'] | v['yard']))))

# 2) 五帧「新增实心」（崖 + 院子）逐格一致 —— §4 G1
base = None
for fid, v in per.items():
    cur = v['dress'] | v['yard']
    if base is None:
        base, base_id = cur, fid
        continue
    gate('FIVE_FRAME[%s] 新增实心 vs %s' % (fid, base_id), cur == base,
         'diff=%d' % len(cur ^ base))

# 3) 五帧院子矩形逐格相同（坐标级，比上面更严）
sig = {f['id']: sorted(tuple(s['rect']) for s in f['shapes']
                       if s.get('label') in ('院墙', '院门')) for f in frames}
gate('YARD_RECT 五帧坐标逐格相同',
     len(set(json.dumps(v) for v in sig.values())) == 1, '')

# 4) 院子（新增实心）∩ 禁入图
for fid, v in per.items():
    gate('YARD∩LOT2[%s] 不打房屋放量' % fid, not (v['yard'] & v['lot2']),
         'n=%d %s' % (len(v['yard'] & v['lot2']), sorted(v['yard'] & v['lot2'])[:6]))
    gate('YARD∩LOT1[%s] 不压房屋本体' % fid, not (v['yard'] & v['lot1']),
         'n=%d' % len(v['yard'] & v['lot1']))
    gate('YARD∩HOT[%s] 不压热点±1' % fid, not (v['yard'] & v['hot']),
         'n=%d %s' % (len(v['yard'] & v['hot']), sorted(v['yard'] & v['hot'])[:6]))
    gate('YARD∩NPC[%s] 不压 NPC±1' % fid, not (v['yard'] & v['npc']),
         'n=%d' % len(v['yard'] & v['npc']))
    gate('YARD∩ROAD[%s] 不压路面' % fid, not (v['yard'] & v['road']),
         'n=%d %s' % (len(v['yard'] & v['road']), sorted(v['yard'] & v['road'])[:6]))
    gate('YARD∩START[%s] 不压出生点' % fid, sc not in v['yard'], str(sc))

# 5) 东街仍然封死 + 院子内部不可达
for fid, v in per.items():
    reach = bfs(sc, v['blocked'])
    gate('BORDER_LEAKS[%s] 可达集不触边界' % fid, not (reach & edge),
         'reach=%d leak=%d' % (len(reach), len(reach & edge)))
    inner = set()
    for X in YARD_X:
        inner |= {(x, y) for x in range(X + 1, X + YARD_W - 1) for y in range(Y_TOP + 1, Y_BOT)}
    gate('YARD_INNER[%s] 院内不可达' % fid, not (inner & reach),
         'inner=%d reached=%d' % (len(inner), len(inner & reach)))
    gaps = {(x, y) for x in (115, 116, 126, 127) for y in range(Y_TOP + 1, Y_BOT)}
    gate('YARD_GAP[%s] 院间草地缝不可达' % fid, not (gaps & reach),
         'gap=%d reached=%d' % (len(gaps), len(gaps & reach)))
    # 只在「东街这一横带」里走：从北侧街面 (106,37) 出发，带内（x106..136 y37..46）
    # 不能走到南侧 y>=45。全域 BFS 会把整张地图的南半边都算进来，没有意义。
    bandcells = {(x, y) for x in range(106, 137) for y in range(37, 47)} - v['blocked']
    seen, q = {(106, 37)}, deque([(106, 37)])
    while q:                      # 只在带内走（和 v6 同一口径：`n in band`）
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n in bandcells and n not in seen:
                seen.add(n)
                q.append(n)
    gate('EASTROW[%s] 街面不得穿到 y>=45' % fid,
         not [c for c in seen if c[1] >= Y_BOT],
         'band 内可达 y>=45 的格数=%d' % len([c for c in seen if c[1] >= Y_BOT]))
    gate('EASTROW[%s] x136 一整列实心' % fid,
         all((136, y) in v['blocked'] for y in range(Y_TOP, Y_BOT + 1)),
         str([y for y in range(Y_TOP, Y_BOT + 1) if (136, y) not in v['blocked']]))
    # 崖在这一横带里只到 y44（y45 是崖脚的草地），所以接口格按 v6 的 CONN 口径
    # 只查 y40..44 —— 那 10 格必须全是崖，不能是我新加的院墙。
    conn = {(x, y) for x in (137, 138) for y in range(40, 45)}
    gate('EASTROW[%s] 接线 10 格全在崖里' % fid, conn <= v['dress'],
         str(sorted(conn - v['dress'])[:6]))
    # 6) 门前三个院子热点必须站得到
    bad = [g for g in GATE_FRONT if (int(g[0] // TILE), int(g[1] // TILE)) not in reach]
    gate('GATE_FRONT[%s] 三处门前可站' % fid, not bad, str(bad))
    hs = [h for h in fby[fid]]
    gate('HOTSPOT_REACH[%s] 三条院门热点可站' % fid,
         len(hs) == 3 and all(
             (int(h['pos'][0] // TILE), int(h['pos'][1] // TILE)) in reach for h in hs),
         'n=%d' % len(hs))
    print('  standable[%s] = %d' % (fid, len(reach)))

print('FAILS', len(fails), fails)
sys.exit(1 if fails else 0)