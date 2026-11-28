# -*- coding: utf-8 -*-
import json, collections
d = json.loads(open('data/frames.json','rb').read().decode('utf-8'))
seen = set()
for f in d['frames']:
    print('=====', f['id'])
    for sh in f['shapes']:
        t = sh.get('type')
        key = (t, tuple(sorted(sh.keys())))
        if key in seen: continue
        seen.add(key)
        s = json.dumps(sh, ensure_ascii=False)
        print(' ', s[:400])
    print('--- keys union:', sorted({k for sh in f['shapes'] for k in sh}))
    break
print()
# all variants across all frames
for f in d['frames']:
    for sh in f['shapes']:
        t = sh.get('type')
        key = (t, tuple(sorted(sh.keys())))
        if key in seen: continue
        seen.add(key)
        print(f['id'], json.dumps(sh, ensure_ascii=False)[:400])