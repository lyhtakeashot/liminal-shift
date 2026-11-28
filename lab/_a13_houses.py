# -*- coding: utf-8 -*-
import io, json
hd = json.load(io.open('_ref/houses/houses_data.json', encoding='utf-8'))
ids = ('mill_a1', 'mill_a2', 'mill_a3', 'shen_a1', 'shen_a2', 'shen_a3',
       'lu_house', 'lu_a2', 'lu_a3', 'zhou_house', 'zhou_a2', 'zhou_a3',
       'zhou_a4', 'shen_a4', 'zheng_a4', 'market', 'school')
byid = {h['id']: h for h in hd}
out = []
for i in ids:
    h = byid.get(i)
    if not h:
        out.append('%s MISSING' % i)
        continue
    out.append('%s lot=%s gate=%s doors=%s' % (i, h.get('lot'), h.get('gate'), h.get('doors')))
io.open('lab/_a13_houses.txt', 'w', encoding='utf-8').write('\n'.join(out))
print(len(hd), 'houses;', len(out), 'listed')