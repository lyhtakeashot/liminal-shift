import json,sys
sys.stdout.reconfigure(encoding='utf-8')
R=14.0
d=json.load(open('lab/_solids_a1_1926.json',encoding='utf-8'))
rects=[tuple(r) for r in d['solid_rects']]
def free(px,py):
    for rx,ry,rw,rh in rects:
        if px-R<rx+rw and rx<px+R and py-R<ry+rh and ry<py+R: return False
    return True
tot=0; bad=[]
xs=[]
for y in range(240,3600,32):
    for x in range(40,4800,32):
        if abs(y-1664)>40: continue
        if free(x,y): tot+=1; xs.append((x,y))
        else: bad.append((x,y))
print('band_total(calc)=',tot)
print('blocked band pts:',bad)
rows=sorted(set(y for _,y in xs)); print('band rows',rows, [len([1 for xx,yy in xs if yy==y]) for y in rows])
# which columns free per row
for y in rows:
    cols=sorted(x for x,yy in xs if yy==y)
    print(y,'first cols',cols[:6],'last cols',cols[-6:],'count',len(cols))
