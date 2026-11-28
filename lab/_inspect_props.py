import json, collections

d = json.load(open('data/frames.json', encoding='utf-8'))
print(type(d), list(d.keys())[:12] if isinstance(d, dict) else len(d))

frames = d['frames'] if isinstance(d, dict) and 'frames' in d else d
if isinstance(frames, dict):
    frs = frames
else:
    frs = {f.get('id', str(i)): f for i, f in enumerate(frames)}

for fid, f in frs.items():
    shapes = f.get('shapes', [])
    cnt = collections.Counter(s.get('label', '') for s in shapes)
    print('==', fid, len(shapes), dict(cnt))
    for si, s in enumerate(shapes):
        lb = s.get('label', '')
        if '路标' in lb or lb == '坝':
            print('  ', fid, si, s.get('type'), lb, s.get('rect'), s.get('center'), s.get('radius'),
                  'solid=', s.get('solid'), 'road=', s.get('road'), 'color=', s.get('color'))