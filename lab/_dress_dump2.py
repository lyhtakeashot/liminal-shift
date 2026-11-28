# -*- coding: utf-8 -*-
import json
d = json.loads(open('data/frames.json','rb').read().decode('utf-8'))
for f in d['frames']:
    print('=====', f['id'], 'shapes', len(f['shapes']))
    roads = [sh for sh in f['shapes'] if sh.get('road')]
    print('  road rects:', len(roads))
    for sh in f['shapes']:
        if sh.get('road'):
            continue
        t=sh.get('type')
        if t=='rect': extra=str(sh['rect'])
        elif t=='circle': extra='c=%s r=%s'%(sh.get('center'),sh.get('radius'))
        elif t=='polygon': extra='pts=%d bbox=%s'%(len(sh['points']), [min(p[0] for p in sh['points']),min(p[1] for p in sh['points']),max(p[0] for p in sh['points']),max(p[1] for p in sh['points'])])
        elif t=='house': extra='id=%s pos=%s'%(sh.get('id'),sh.get('pos'))
        print('  %-8s solid=%-5s label=%-4s %s'%(t,sh.get('solid'),repr(sh.get('label','')),extra))
    print('  hotspots:', [(h['title'], h['pos'], h.get('reach')) for h in f['hotspots']])
    print('  hearsay:', [(h['scene'], h['at'], h['radius']) for h in f.get('hearsay',[])])