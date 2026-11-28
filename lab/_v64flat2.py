import json,sys
sys.stdout.reconfigure(encoding="utf-8")
m=json.load(open("lab/_arcmask.json"))
def setc(gx,gy,v):
    if 0<=gx<150 and 0<=gy<112: m[gy][gx]=v
# 东：行48..49 与 54..55 岩壁探到 135（含 135）；行50..53 岩壁退到 137（黑格占 136）
for gy in (48,49,54,55):
    for gx in range(134,137): setc(gx,gy,True)
for gy in range(50,54):
    for gx in range(134,137): setc(gx,gy,False)
# 西：行48..49 与 54..55 岩壁到 10；行50..53 退到 7（黑格占 8）
for gy in (48,49,54,55):
    for gx in range(8,12): setc(gx,gy,True)
for gy in range(50,54):
    for gx in range(7,11): setc(gx,gy,False)
json.dump(m,open("lab/_arcmask.json","w"))
for gy in range(47,57):
    row=m[gy]; iv=[]; i=0
    while i<150:
        if row[i]:
            j=i
            while j<150 and row[j]: j+=1
            iv.append((i,j-1)); i=j
        else: i+=1
    print(gy,iv)
