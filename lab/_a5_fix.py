import io, json
p = r'_ref/houses/houses_data.json'
s = io.open(p, encoding='utf-8', newline='').read()
data = json.loads(s)
hit = None
for h in data:
    if h['id'] == 'shen_a5':
        hit = h
assert hit is not None
assert hit['gate'] == [] and hit['doors'] == [], (hit['gate'], hit['doors'])
hit['doors'] = [[26, 24]]
hit['gate'] = [[29, 33]]
out = json.dumps(data, ensure_ascii=False, indent=2)
with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
    f.write(out)
print('written', len(out.encode('utf-8')), 'bytes; houses', len(data))
