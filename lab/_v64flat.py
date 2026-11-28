import json,sys
sys.stdout.reconfigure(encoding="utf-8")
m=json.load(open("lab/_arcmask.json"))
for gy in range(50,54):
    for gx in (134,135):
        if 0<=gx<150: m[gy][gx]=False
    for gx in (9,10):
        if 0<=gx<150: m[gy][gx]=False
json.dump(m,open("lab/_arcmask.json","w"))
print("洞口整平：东 行50..53 清掉 134/135，西 清掉 9/10")
for gy in range(49,55):
    row=m[gy]; iv=[]; i=0
    while i<150:
        if row[i]:
            j=i
            while j<150 and row[j]: j+=1
            iv.append((i,j-1)); i=j
        else: i+=1
    print(gy,iv)
