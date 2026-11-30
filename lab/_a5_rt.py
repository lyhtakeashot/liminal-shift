import io, json
p = r'_ref/houses/houses_data.json'
s = io.open(p, encoding='utf-8').read()
data = json.loads(s)
for sep in (('\n','') ,):
    pass
cand = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
cand2 = json.dumps(data, ensure_ascii=False, indent=2)
print('roundtrip+nl byte-identical:', cand == s, '| no-trailing-nl:', cand2 == s)
# 找到 shen_a5 的 gate / doors 文本片段
i = s.find('"id": "shen_a5"')
seg = s[i:i+3000]
for key in ('"gate"', '"doors"'):
    j = seg.find(key)
    print('----', key, 'at rel', j)
    print(seg[j:j+160])
