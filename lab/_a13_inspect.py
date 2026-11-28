# -*- coding: utf-8 -*-
"""Dump a readable model of frames.json / houses_data.json to a UTF-8 file."""
import io, json
from collections import Counter, OrderedDict

OUT = io.open('lab/_a13_dump.txt', 'w', encoding='utf-8')

def p(*a):
    OUT.write(' '.join(str(x) for x in a) + '\n')

d = json.load(io.open('data/frames.json', encoding='utf-8'))
p('world', json.dumps(d['world']), 'start_frame', d['start_frame'], 'start_pos', d['start_pos'],
  'safe', d['safe_top'], d['safe_bottom'])

for f in d['frames']:
    p('=' * 90)
    p('FRAME', f['id'], 'year', f['year'], 'ground', json.dumps(f.get('ground'), ensure_ascii=False),
      'note', json.dumps(f.get('_note'), ensure_ascii=False))
    p('  keys', list(f.keys()))
    p('  shapes', len(f['shapes']), 'labels', dict(Counter(x.get('label', '<none>') for x in f['shapes'])))
    p('  hotspots', len(f['hotspots']))
    for i, h in enumerate(f['hotspots']):
        p('    H%02d' % i, json.dumps(h, ensure_ascii=False))
    for i, s in enumerate(f['shapes']):
        t = s.get('type')
        keys = OrderedDict()
        for k, v in s.items():
            if k in ('pts',):
                keys[k] = '<%d pts> %s' % (len(v), v[:6])
            elif k == 'pos':
                keys[k] = v
            else:
                keys[k] = v
        p('    S%03d' % i, json.dumps(keys, ensure_ascii=False))
OUT.close()

hd = json.load(io.open('_ref/houses/houses_data.json', encoding='utf-8'))
with io.open('lab/_a13_dump.txt', 'a', encoding='utf-8') as fh:
    fh.write('\n' + '#' * 90 + '\n')
    fh.write('houses_data keys: %s\n' % (list(hd.keys()) if isinstance(hd, dict) else type(hd)))
    fh.write(json.dumps(hd, ensure_ascii=False, indent=1)[:20000])
print('ok')