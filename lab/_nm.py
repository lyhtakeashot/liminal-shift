import json, io, re
data = json.load(io.open(r'_ref/houses/houses_data.json', encoding='utf-8'))
for h in data:
    if h['id'] in ('shen_a4','shen_a5'):
        print(h['id'], '| name =', h.get('name'), '| keys =', sorted(h.keys()))
