import json

d = json.load(open('data/frames.json', encoding='utf-8'))
print('world', d.get('world'), 'start', d.get('start_frame'), d.get('start_pos'))
frs = d['frames']
print('frames type', type(frs), len(frs))
for fi, f in enumerate(frs):
    fid = f.get('id', f.get('frame', fi))
    shapes = f.get('shapes', [])
    print('==', fi, fid, len(shapes))
    for si, s in enumerate(shapes):
        lb = s.get('label', '')
        if '路标' in lb or '坝' in lb:
            print('  ', si, s.get('type'), ascii(lb), s.get('rect'), s.get('solid'), s.get('road'), s.get('color'))