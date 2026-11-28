import json, sys, io

old = json.load(open('lab/_old_frames.json', 'r', encoding='utf-8'))
new = json.load(open('data/frames.json', 'r', encoding='utf-8'))

changed = []

def walk(a, b, path):
    if type(a) is not type(b):
        changed.append((path, type(a).__name__, type(b).__name__))
        return
    if isinstance(a, dict):
        for k in set(a) | set(b):
            if k not in a or k not in b:
                changed.append((path + '/' + str(k), 'missing', 'missing'))
            else:
                walk(a[k], b[k], path + '/' + str(k))
    elif isinstance(a, list):
        if len(a) != len(b):
            changed.append((path + '/len', len(a), len(b)))
        for i in range(min(len(a), len(b))):
            walk(a[i], b[i], path + '/' + str(i))
    else:
        if a != b:
            changed.append((path, a, b))

walk(old, new, '')
print('total_changed_paths=%d' % len(changed))
for p, a, b in changed:
    sa, sb = str(a), str(b)
    if len(sa) > 60: sa = sa[:60] + '...'
    if len(sb) > 60: sb = sb[:60] + '...'
    print('  %s  %s -> %s' % (p, sa, sb))

# 把改动的 path 归并到「帧 + 形状」
touched = set()
for p, _, _ in changed:
    parts = p.split('/')
    if len(parts) >= 4 and parts[1] == 'frames':
        touched.add('/'.join(parts[:5]))
print('touched_prefixes=%s' % sorted(touched))

for fi in (3, 4):
    fr = new['frames'][fi]
    print('--- frame %d %s solid/points ---' % (fi, fr.get('id') or fr.get('name')))
    for i, s in enumerate(fr['shapes']):
        print('  shapes[%d] kind=%s solid=%s npoints=%d pts_head=%s' % (
            i, s.get('kind'), s.get('solid'), len(s.get('points', [])),
            s.get('points', [])[:2]))