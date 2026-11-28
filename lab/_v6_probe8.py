# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
fr = json.load(open('data/frames.json', encoding='utf-8'))
for f in fr['frames']:
    print('==', f['id'])
    for h in f.get('hotspots', []):
        print('   ', h)
    break
# river points of a5
f5 = fr['frames'][-1]
for s in f5['shapes']:
    if s.get('label') == '河':
        print('river keys', list(s.keys()), 'npts', len(s['points']))
        print('first 6', s['points'][:6])
        print('last 6', s['points'][-6:])
    if s.get('label') == '坝':
        print('坝', s)
    if s.get('label', '').startswith('老井'):
        print('well', s)
    if s.get('label') == '老槐':
        print('tree', s)
    if s.get('label') == '岛':
        print('island', s)
    if s.get('label') == '' and s.get('type') == 'rect':
        print('field', s)
    if s.get('label') == '路标':
        print('sign', s)
    if s.get('label') == '路':
        print('road', s)
print('start_pos', fr['start_pos'])
print('npc file:')
print(open('data/npc.json', encoding='utf-8').read()[:600])