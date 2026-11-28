# 修南北车道与环道的 1 格缺口（a4/a5 两帧）。
# 做法：先验证 json 往返字节完全一致（确保只改数值、不动格式），再改。
import json, sys

PATH = 'data/frames.json'
raw = open(PATH, 'rb').read()
text = raw.decode('utf-8')
d = json.loads(text)

# 1) 往返一致性（含尾随换行）
out = json.dumps(d, indent=2, ensure_ascii=False)
same = (out == text) or (out + '\n' == text)
print('roundtrip_identical=%s  (len_text=%d len_dump=%d, tail=%r)' % (
    same, len(text), len(out), text[-2:]))
if not same:
    print('ABORT: 格式不能往返，改用文本级修改')
    sys.exit(1)

changed = 0
for fi in (3, 4):
    sh = d['frames'][fi]['shapes']
    # 北车道：y 1360 -> 1376（环道外沿）
    for p in sh[4]['points']:
        if p[1] == 1360:
            p[1] = 1376
            changed += 1
    # 南车道：y 1968 -> 1952（环道外沿）
    for p in sh[5]['points']:
        if p[1] == 1968:
            p[1] = 1952
            changed += 1

print('points_changed=%d (期望 8：2 帧 × 2 形状 × 2 点)' % changed)
if changed != 8:
    print('ABORT: 改动点数不对')
    sys.exit(1)

open(PATH, 'w', encoding='utf-8', newline='\n').write(json.dumps(d, indent=2, ensure_ascii=False) + ('\n' if text.endswith('\n') else ''))
print('written=%s' % PATH)