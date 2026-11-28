import json,sys,os
sys.path.insert(0,"lab")
import _dress_verify as DV
houses=DV.load_houses()
def load(p): return json.load(open(p,encoding="utf-8"))
before=load("lab/_frames_before_v4.json"); after=DV.load_frames()
def rects(doc,i):
    return DV.solid_rects_of_frame(doc["frames"][i],houses)
R0=[rects(before,i) for i in range(5)]; R1=[rects(after,i) for i in range(5)]
ids=[f["id"] for f in after["frames"]]
# 采样点 = greybox_check.gd:_scan_reach 的网格
pts=[(x,y) for y in range(240,3600,32) for x in range(40,4800,32)]
def stat(RS):
    st=sum(1 for (x,y) in pts if DV.is_free(RS[0],x,y))
    fa=sum(1 for (x,y) in pts if all(DV.is_free(r,x,y) for r in RS))
    return st,fa
s0,f0=stat(R0); s1,f1=stat(R1)
print("standable %d -> %d (Δ%d)"%(s0,s1,s1-s0))
print("to_a5     %d -> %d (Δ%d)"%(f0,f1,f1-f0))
# 「新增实心格 ∩ 原本可达格」逐点口径（与 greybox 同网格）
drop_pts=[(x,y) for (x,y) in pts if all(DV.is_free(r,x,y) for r in R0) and not all(DV.is_free(r,x,y) for r in R1)]
print("EXPLAINED_POINTS(to_a5 网格口径)=%d"%len(drop_pts))
# 格口径
def freemap(RS): return DV.frame_freemap(RS)
FB=[freemap(r) for r in R0]; FA=[freemap(r) for r in R1]
newf=set()
for gy in range(112):
    for gx in range(150):
        if all(FB[i][gy][gx] for i in range(5)) and not all(FA[i][gy][gx] for i in range(5)):
            newf.add((gx,gy))
print("EXPLAINED_CELLS(格口径,原本五帧可站且现在不可)=%d"%len(newf))
# 可站格数
for i in range(5):
    b=sum(1 for row in FB[i] for v in row if v); a=sum(1 for row in FA[i] for v in row if v)
    print("  %s free %d -> %d (Δ%d)"%(ids[i],b,a,a-b))
# 最大连通可玩区（a1 after）
free=FA[0]; seen=set(); best=None
for gy in range(112):
    for gx in range(150):
        if free[gy][gx] and (gx,gy) not in seen:
            q=[(gx,gy)]; seen.add((gx,gy)); comp=[]
            while q:
                cx,cy=q.pop(); comp.append((cx,cy))
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx,ny=cx+dx,cy+dy
                    if 0<=nx<150 and 0<=ny<112 and free[ny][nx] and (nx,ny) not in seen:
                        seen.add((nx,ny)); q.append((nx,ny))
            if best is None or len(comp)>len(best): best=comp
xs=[c[0] for c in best]; ys=[c[1] for c in best]
print("A1 最大连通可玩区: %d 格  gx%d..%d gy%d..%d"%(len(best),min(xs),max(xs),min(ys),max(ys)))
