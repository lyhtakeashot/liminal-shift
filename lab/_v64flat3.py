import json,sys
sys.stdout.reconfigure(encoding="utf-8")
m=json.load(open("lab/_arcmask.json"))
def setc(gx,gy,v):
    if 0<=gx<150 and 0<=gy<112: m[gy][gx]=v
# 东：洞行50..53 岩壁退到 137（黑格占 136）；其余相邻行把 136 补齐成墙面
for gy in range(50,54):
    for gx in range(134,137): setc(gx,gy,False)
for gy in (49,54):
    setc(136,gy,True)
    setc(135,gy,False)
# 西：洞行50..53 岩壁退到 7（黑格占 8 右侧那一格 = 8? ）——镜像：墙面在 9，洞行岩壁止于 8，黑格占 9
for gy in range(50,54):
    for gx in range(8,12): setc(gx,gy,False)
    setc(8,gy,True)   # 岩壁止于 8
for gy in (49,54):
    setc(9,gy,True); setc(10,gy,False)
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
