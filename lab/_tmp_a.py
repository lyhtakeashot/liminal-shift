import json,os,sys,glob
sys.stdout.reconfigure(encoding='utf-8')
ROOT='.'
TILE=32; GW,GH=150,112
R=14.0
def raster_rects(rects):
    out=set()
    for rx,ry,rw,rh in rects:
        if rw<=0 or rh<=0: continue
        x0,y0=rx-R,ry-R; x1,y1=rx+rw+R,ry+rh+R
        gx0=max(0,int(x0//TILE)); gy0=max(0,int(y0//TILE))
        gx1=min(GW-1,int((x1-1e-6)//TILE)); gy1=min(GH-1,int((y1-1e-6)//TILE))
        for gy in range(gy0,gy1+1):
            py=gy*TILE+16.0
            if not (py-R<ry+rh and ry<py+R): continue
            for gx in range(gx0,gx1+1):
                px=gx*TILE+16.0
                if px-R<rx+rw and rx<px+R: out.add((gx,gy))
    return out
frames={}
for p in sorted(glob.glob('lab/_solids_*.json')):
    d=json.load(open(p,encoding='utf-8'))
    frames[d['id']]=d
union=set()
for fid,d in frames.items():
    s=raster_rects([tuple(r) for r in d['solid_rects']])
    print(fid,'solid cells(probe)=',len(s))
    frames[fid]['cells']=s
    union|=s
print('union solid cells=',len(union))
# house shapes footprint from frames.json? use solid cells of each frame
json.dump({k:sorted([list(c) for c in v['cells']]) for k,v in frames.items()},open('lab/_tmp_solid_cells.json','w'))
# west leading
bad_rows=[y for y in range(GH) if (0,y) in union]
print('west rows with (0,y) solid:',len(bad_rows),bad_rows[:40])
print('east rows with (149,y) solid:',len([y for y in range(GH) if (149,y) in union]))
print('south cols with (x,111) solid:',len([x for x in range(GW) if (x,111) in union]))
print('north cols with (x,0) solid:',len([x for x in range(GW) if (x,0) in union]))
