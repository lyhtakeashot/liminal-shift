# -*- coding: utf-8 -*-
import json
P='_ref/houses/houses_data.json'
raw=open(P,'rb').read()
print('bytes',len(raw))
d=json.loads(raw.decode('utf-8'))
print('count',len(d))
for h in d:
    print(h.get('id'), '|', h.get('name'), '| lot', h.get('lot'), '| keys', sorted(h.keys()))
print()
print(json.dumps(d[0], ensure_ascii=False, indent=1)[:3000])