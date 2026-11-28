import json,sys
sys.stdout.reconfigure(encoding='utf-8')
TILE=32
d=json.load(open('data/frames.json',encoding='utf-8'))
for f in d['frames']:
    print('==',f['id'])
    for i,s in enumerate(f['shapes']):
        lab=str(s.get('label',''))
        if s.get('road') or '路' in lab:
            print('  #%d type=%s road=%s label=%r solid=%s'%(i,s.get('type'),s.get('road'),lab,s.get('solid')), end=' ')
            if s.get('type')=='rect':
                print('rect',s['rect'])
            elif s.get('type')=='polygon':
                pts=s['points']; xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
                print('poly bbox px',min(xs),min(ys),max(xs),max(ys),'cells gx%.1f..%.1f gy%.1f..%.1f'%(min(xs)/32,max(xs)/32,min(ys)/32,max(ys)/32))
            else:
                print(s.get('type'))
