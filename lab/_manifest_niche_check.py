import io, json
d = json.load(io.open('_ref/art/_assets_a1a3/_a1a3_assets.json', encoding='utf-8'))
for p in d['props']:
    if p.get('id') == 'qiangji_ankan_1x4':
        print(json.dumps(p, ensure_ascii=False))
    if '龛' in str(p.get('short', '')):
        pass
# 顺便数一下 props 里 short=暗龛 的条目
n = [p['id'] for p in d['props'] if p.get('short') == '暗龛']
print('short=暗龛 ids:', n)