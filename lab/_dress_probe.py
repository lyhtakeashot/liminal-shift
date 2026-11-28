# -*- coding: utf-8 -*-
"""读 data/frames.json，打印结构概览（只读）。"""
import json, sys, collections

P = 'data/frames.json'
raw = open(P, 'rb').read()
print('bytes', len(raw))
d = json.loads(raw.decode('utf-8'))
print('top type', type(d).__name__)
if isinstance(d, dict):
    for k, v in d.items():
        print(' key', k, type(v).__name__, (len(v) if hasattr(v, '__len__') else v))

frames = d['frames'] if isinstance(d, dict) and 'frames' in d else d
print('frames type', type(frames).__name__, len(frames))
for f in frames:
    if isinstance(f, dict):
        print('--', f.get('id'), 'keys=', list(f.keys()))
        for kk in f.keys():
            v = f[kk]
            if isinstance(v, list):
                print('    ', kk, 'list', len(v), 'first=', json.dumps(v[0], ensure_ascii=False)[:200] if v else None)
            elif isinstance(v, dict):
                print('    ', kk, 'dict', list(v.keys())[:12])
            else:
                print('    ', kk, repr(v)[:120])
        break