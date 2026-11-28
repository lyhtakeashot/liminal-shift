import json, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def pngs(root):
    out = []
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.lower().endswith('.png'):
                out.append(os.path.join(dp, f).replace(os.sep, '/'))
    return sorted(out)

man = json.load(open('_ref/art/_assets_a1a3/_a1a3_assets.json', encoding='utf-8'))
ref = set(p['path'].replace(os.sep, '/').replace('\\', '/') for p in man.get('props', []))
print('manifest props', len(ref))

for root in ['美术资产', 'assets/village/_classmate', 'assets/village/props', 'assets/village/scene', 'assets/village/houses']:
    ps = pngs(root)
    r = [p for p in ps if p in ref]
    print(root, 'png=', len(ps), 'manifest_ref=', len(r))

print('--- classmate referenced ---')
print(sorted(p for p in pngs('assets/village/_classmate') if p in ref))
print('--- village/props referenced ---')
print(len([p for p in pngs('assets/village/props') if p in ref]))