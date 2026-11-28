# -*- coding: utf-8 -*-
import json, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('data/frames.json', encoding='utf-8'))
print('top keys', list(d.keys()))
print('world', d['world'], 'start_frame', d['start_frame'], 'start_pos', d['start_pos'])
for f in d['frames']:
    c = collections.Counter(s.get('type') for s in f['shapes'])
    labs = collections.Counter(str(s.get('label', '')) for s in f['shapes'])
    notes = collections.Counter(str(s.get('note', ''))[:14] for s in f['shapes'])
    print('\nFRAME', f['id'], f['year'], 'shapes', len(f['shapes']), dict(c))
    print(' labels', dict(labs))
    print(' notes', dict(notes))
    print(' keys', [k for k in f.keys()])
    print(' hotspot n=', len(f.get('hotspots', [])))
    for h in f.get('hotspots', []):
        print('   hot', h)
    if f.get('hearsay'):
        print(' hearsay', f['hearsay'])