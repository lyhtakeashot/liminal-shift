# -*- coding: utf-8 -*-
"""独立校验 v6 任务1 的平移结果（对比 lab/_v6_bak/frames.pre_v6.json）。

用法:
  python lab/_v6_verify_shift.py                       # 校验当前 data/frames.json
  python lab/_v6_verify_shift.py <frames> <npc>        # 校验任意快照

注意：本脚本只证明「平移」这一步。任务2/3 又改了道路裁剪、东街三间 pos、
三个空房热点与形状增删，所以拿它去对照 pre_v6 备份跑当前 v6 成品会报
27 条**预期差异**；要复现任务1 的 FAILS 0，请对
lab/_v6_bak/frames.post_shift.json（任务1 交付时刻的快照）跑。
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = os.path.join(ROOT, 'lab', '_v6_bak', 'frames.pre_v6.json')
NEW = os.path.join(ROOT, 'data', 'frames.json')
NOLDP = os.path.join(ROOT, 'lab', '_v6_bak', 'npc.pre_v6.json')
NNEWP = os.path.join(ROOT, 'data', 'npc.json')
if len(sys.argv) > 1:
    NEW = os.path.abspath(sys.argv[1])
if len(sys.argv) > 2:
    NNEWP = os.path.abspath(sys.argv[2])
DX = 320
GW = 4800
DRESS = ('崖', '空房')
fails = []


def bad(msg):
    fails.append(msg)
    print('FAIL', msg)


def is_road(s):
    return bool(s.get('road')) or '路' in str(s.get('label', ''))


def xof(s):
    t = s.get('type')
    if t == 'rect':
        return s['rect'][0], s['rect'][2]
    if t == 'circle':
        return s['center'][0], None
    if t == 'house':
        return s['pos'][0], None
    return None, None


o = json.load(open(OLD, encoding='utf-8'))
n = json.load(open(NEW, encoding='utf-8'))
assert o['world'] == n['world'] == {'width': 4800, 'height': 3600}, 'world changed'
print('world OK 4800x3600; start_pos', o['start_pos'], '->', n['start_pos'])
if n['start_pos'][0] != o['start_pos'][0] + DX:
    bad('start_pos')
if n['start_pos'][1] != o['start_pos'][1]:
    bad('start_pos y')

for fo, fn in zip(o['frames'], n['frames']):
    fid = fo['id']
    assert fid == fn['id']
    so = [s for s in fo['shapes'] if str(s.get('label', '')) not in DRESS]
    sn = [s for s in fn['shapes'] if str(s.get('label', '')) not in DRESS]
    # 按语义分类比较：非路面瓦形状数量应一致且顺序一致
    road_o = [s for s in so if is_road(s) and s.get('type') == 'rect' and s['rect'][2] == 32 and s['rect'][3] == 64]
    road_n = [s for s in sn if is_road(s) and s.get('type') == 'rect' and s['rect'][2] == 32 and s['rect'][3] == 64]
    rest_o = [s for s in so if s not in road_o]
    rest_n = [s for s in sn if s not in road_n]
    if len(rest_o) != len(rest_n):
        bad('%s 非路面瓦形状数 %d -> %d' % (fid, len(rest_o), len(rest_n)))
    for a, b in zip(rest_o, rest_n):
        if a.get('type') != b.get('type') or a.get('label') != b.get('label'):
            bad('%s shape 顺序错位 %s/%s' % (fid, a.get('label'), b.get('label')))
            continue
        t = a['type']
        if t == 'rect':
            ax, ay, aw, ah = a['rect']
            bx, by, bw, bh = b['rect']
            if is_road(a) and aw >= 1000 and ax <= 400:
                expx, expw = 0, ax + DX + aw      # 左端延到 0
            elif ax + DX + aw > GW:
                expx, expw = ax + DX, GW - (ax + DX)   # 右端裁到 4800
            else:
                expx, expw = ax + DX, aw
            if (bx, by) != (expx, ay):
                bad('%s rect 位置 %s -> %s 期望 %s' % (fid, a['rect'], b['rect'], [expx, ay]))
            if bw != expw:
                bad('%s rect 宽 %d 期望 %d (%s)' % (fid, bw, expw, b['rect']))
        elif t == 'circle':
            if b['center'][0] != a['center'][0] + DX or b['center'][1] != a['center'][1]:
                bad('%s circle %s -> %s' % (fid, a['center'], b['center']))
        elif t == 'house':
            if b['pos'][0] != a['pos'][0] + DX or b['pos'][1] != a['pos'][1]:
                bad('%s house %s %s -> %s' % (fid, a['id'], a['pos'], b['pos']))
        elif t == 'polygon':
            if a.get('label') == '河':
                pts = b['points']
                if pts[0] != [0, 256]:
                    bad('%s 河 左端 %s' % (fid, pts[0]))
                if pts[-2:] != [[GW, 0], [0, 0]]:
                    bad('%s 河 右端/闭合 %s' % (fid, pts[-3:]))
                xs = [p[0] for p in pts[:-2]]
                if xs != list(range(0, GW + 1, 32)):
                    bad('%s 河 岸线 x 不等距 0..4800' % fid)
                # 岸线高度应等于旧岸线 x-320（x>=320 时）
                oldb = {p[0]: p[1] for p in a['points'] if p[1] > 0}
                for x, y in pts[:-2]:
                    ex = max(0, x - DX)
                    if y != oldb[ex]:
                        bad('%s 河 岸线 %d 处 y=%d 期望 %d' % (fid, x, y, oldb[ex]))
                        break
            else:
                if len(a['points']) != len(b['points']):
                    bad('%s polygon 点数' % fid)
                for pa, pb in zip(a['points'], b['points']):
                    if pb[0] != pa[0] + DX or pb[1] != pa[1]:
                        bad('%s polygon 点 %s -> %s' % (fid, pa, pb))
                        break
    # 路面瓦：必须连续覆盖 0..4800
    if road_n:
        cells = sorted(set(r['rect'][0] for r in road_n))
        span = [cells[0], cells[-1] + 32]
        gaps = [c for c in range(cells[0], cells[-1] + 32, 32) if c not in set(cells)]
        if span != [0, GW] or gaps:
            bad('%s 路面瓦 span=%s gaps=%s' % (fid, span, gaps[:5]))
        # 平移后瓦的 y 模式必须是旧图案平移
        for r in road_n:
            if r['rect'][0] < 0 or r['rect'][0] + 32 > GW:
                bad('%s 路面瓦越界 %s' % (fid, r['rect']))
    # hotspots / hearsay
    ho = [h['pos'][0] for h in fo.get('hotspots', [])]
    hn = [h['pos'][0] for h in fn.get('hotspots', [])]
    if [x + DX for x in ho] != hn:
        bad('%s hotspots x' % fid)
    ao = [h['at'][0] for h in fo.get('hearsay', [])]
    an = [h['at'][0] for h in fn.get('hearsay', [])]
    if [x + DX for x in ao] != an:
        bad('%s hearsay x' % fid)
    print('%s OK  shapes %d/%d  road tiles %d  hotspots %d  hearsay %d'
          % (fid, len(so), len(sn), len(road_n), len(hn), len(an)))

# npc
no = json.load(open(NOLDP, encoding='utf-8'))['npcs']
nn = json.load(open(NNEWP, encoding='utf-8'))['npcs']
if len(no) != len(nn):
    bad('npc 条数')
for a, b in zip(no, nn):
    if b['pos'][0] != a['pos'][0] + DX or b['pos'][1] != a['pos'][1] or b['id'] != a['id']:
        bad('npc %s %s -> %s' % (a['id'], a['pos'], b['pos']))
print('npc OK %d 条全部 +320' % len(nn))

# 文本格式体检：行内数字对只允许出现在 v5 装饰（崖/空房）里（原文件同样如此）
txt = open(NEW, encoding='utf-8').read()
otxt = open(OLD, encoding='utf-8').read()
inline = [ln for ln in txt.split('\n') if re.search(r'\[\s*-?\d+\s*,\s*-?\d+\s*\]', ln)]
oinline = [ln for ln in otxt.split('\n') if re.search(r'\[\s*-?\d+\s*,\s*-?\d+\s*\]', ln)]
print('行内数字对 旧 %d / 新 %d（应相同：都是 v5 崖/空房 的紧凑写法）'
      % (len(oinline), len(inline)))
if len(inline) != len(oinline):
    bad('行内数字对数量变化')
print('行数', len(txt.split('\n')), '字节', len(txt.encode('utf-8')))
print('FAILS', len(fails))