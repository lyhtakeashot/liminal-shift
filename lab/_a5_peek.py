import io, re
p = r'_ref/houses/houses_data.json'
s = io.open(p, encoding='utf-8').read()
print('bytes', len(s.encode('utf-8')), 'nl', s.count('\n'))
i = s.find('"shen_a5"')
print(s[i-40:i+1200].replace('\\n','\\n'))
