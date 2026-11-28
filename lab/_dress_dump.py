# -*- coding: utf-8 -*-
import json, collections
d = json.loads(open('data/frames.json','rb').read().decode('utf-8'))
TILE=32; W,H=150,112
npcd = json.loads(open('data/npc.json','rb').read().decode('utf-8'))
print('npc.json type', type(npcd).__name__)
print(json.dumps(npcd, ensure_ascii=False)[:1500])
print()
for f in d['frames']:
    print('=====', f['id'], 'shapes', len(f['shapes']))
    for i,sh in enumerate(f['shapes']):
        t=sh.get('type'); extra=''
        if t=='rect': extra=str(sh['rect'])
        elif t=='circle': extra='c=%s r=%s'%(sh.get('center'),sh.get('radius'))
        elif t=='polygon': extra='pts=%d bbox=%s'%(len(sh['points']), [min(p[0] for p in sh['points']),min(p[1] for p in sh['points']),max(p[0] for p in sh['points']),max(p[1] for p in sh['points'])])
        elif t=='house': extra='id=%s pos=%s'%(sh.get('id'),sh.get('pos'))
        print('  [%3d] %-8s solid=%-5s label=%-4s road=%-5s %s'%(i,t,sh.get('solid'),repr(sh.get('label','')),sh.get('road'),extra))
    print('  hotspots:', [(h['title'], h['pos'], h.get('reach')) for h in f['hotspots']])
    print('  hearsay:', [(h['scene'], h['at'], h['radius']) for h in f.get('hearsay',[])])