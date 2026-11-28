import sys
sys.path.insert(0,"lab")
import _dress_verify as DV
houses=DV.load_houses(); after=DV.load_frames()
R=[DV.solid_rects_of_frame(after["frames"][i],houses) for i in range(5)]
FM=DV.frame_freemap(R[0]); seen=set(); best=[]
for gy in range(112):
    for gx in range(150):
        if FM[gy][gx] and (gx,gy) not in seen:
            q=[(gx,gy)]; seen.add((gx,gy)); comp=[]
            while q:
                cx,cy=q.pop(); comp.append((cx,cy))
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx,ny=cx+dx,cy+dy
                    if 0<=nx<150 and 0<=ny<112 and FM[ny][nx] and (nx,ny) not in seen:
                        seen.add((nx,ny)); q.append((nx,ny))
            if len(comp)>len(best): best=comp
print("A1 最大连通可玩区 = %d 格 / %d (%.1f%%)"%(len(best),150*112,100.0*len(best)/16800))
inner=[c for c in best if c[1]>=11]
xs=[c[0] for c in inner]; ys=[c[1] for c in inner]
print("去掉北岸 gy<11 后 gx%d..%d gy%d..%d = %d 格"%(min(xs),max(xs),min(ys),max(ys),len(inner)))
north=[c for c in best if c[1]<11]
print("北岸带 gy0..10 连通格 %d"%len(north))
