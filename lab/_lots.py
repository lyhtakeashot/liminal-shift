import json
d = json.load(open('_ref/houses/houses_data.json', encoding='utf-8'))
for h in d:
    if h['id'] in ('shen_a2','shen_a3','shen_a4','shen_a5','zhou_a2'):
        print(h['id'], 'lot=', h.get('lot'), 'gate=', h.get('gate'), 'pos_hint=', h.get('pos'))
