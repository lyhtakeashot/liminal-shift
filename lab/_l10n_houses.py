# -*- coding: utf-8 -*-
"""列 houses_data 里的 house id/name 与 clue 家具 name（用于核对 house_shape 的键与拼出来的标题）。"""
import json

d = json.load(open('_ref/houses/houses_data.json', encoding='utf-8'))
rows = []
if isinstance(d, list):
    houses = d
else:
    houses = d.get('houses', [])
for h in houses:
    if isinstance(h, dict):
        rows.append('HOUSE id=%s name=%s' % (h.get('id'), h.get('name')))
        for f in h.get('furniture', []):
            rows.append('    FURN name=%s short=%s clue=%s' % (f.get('name'), f.get('short'), f.get('clue')))
open('lab/_l10n_houses.txt', 'w', encoding='utf-8', newline='\n').write('\n'.join(rows))
print('rows', len(rows))