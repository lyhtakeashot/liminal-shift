import json,sys
sys.stdout.reconfigure(encoding="utf-8")
mask=json.load(open("lab/_arcmask.json"))
for y in range(0,112):
    row=mask[y]; iv=[]; i=0
    while i<150:
        if row[i]:
            j=i
            while j<150 and row[j]: j+=1
            iv.append((i,j-1)); i=j
        else: i+=1
    if iv: print("%3d %s"%(y," ".join("%d-%d"%t for t in iv)))
