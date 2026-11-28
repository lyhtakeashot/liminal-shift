import json,sys
sys.path.insert(0,"lab")
import _dress_verify as DV
houses=DV.load_houses()
before=json.load(open("lab/_frames_before_v4.json",encoding="utf-8")); after=DV.load_frames()
R0=[DV.solid_rects_of_frame(before["frames"][i],houses) for i in range(5)]
R1=[DV.solid_rects_of_frame(after["frames"][i],houses) for i in range(5)]
pts=[(x,y) for y in range(240,3600,32) for x in range(40,4800,32)]
for name,key in (("standable",0),("to_a5",None)):
    def ok(RS,x,y):
        return DV.is_free(RS[key],x,y) if key is not None else all(DV.is_free(r,x,y) for r in RS)
    b=sum(1 for (x,y) in pts if ok(R0,x,y)); a=sum(1 for (x,y) in pts if ok(R1,x,y))
    blk=sum(1 for (x,y) in pts if ok(R0,x,y) and not ok(R1,x,y))
    freed=sum(1 for (x,y) in pts if (not ok(R0,x,y)) and ok(R1,x,y))
    print("%-10s %d -> %d (Δ%+d) = 新挡 %d - 放开 %d"%(name,b,a,a-b,blk,freed))
# v3 dress 放开点
v3=lambda s: str(s.get("label","")) in ("崖","坡肩","围栏")
R3=[[r for r in DV.solid_rects_of_frame({"shapes":[s for s in before["frames"][i]["shapes"] if v3(s)]},houses)] for i in range(5)]
p3=sum(1 for (x,y) in pts if all(not all(DV.is_free(r,x,y) for r in [R3[i][0]]) or True for i in [0]))
freeA=sum(1 for (x,y) in pts if all(DV.is_free(r,x,y) for r in R1))
blk3=sum(1 for (x,y) in pts if (not all(DV.is_free(r,x,y) for r in R3[i] for i in [0])) and all(DV.is_free(r,x,y) for r in R1))
print("采样点被 v3 崖/坡肩/围栏 挡住且现在可站 =",blk3)
# 最大连通区（a1 after）与内缘包围盒
FM=DV.frame_freemap(R1[0]); seen=set(); best=[]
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
inner=[c for c in best if c[1]>=11]
xs=[c[0] for c in inner]; ys=[c[1] for c in inner]
print("A1 最大连通区 %d 格；去掉北岸 gy<11 后 gx%d..%d gy%d..%d (%d 格)"%(len(best),min(xs),max(xs),min(ys),max(ys),len(inner)))
