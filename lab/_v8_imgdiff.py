import os,sys
from PIL import Image
R=r"D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift\assets\village\houses"
def px(p):
    im=Image.open(p).convert("RGBA"); return im
for fam in ("lu","zhou","zheng"):
    d=os.path.join(R,fam)
    if not os.path.isdir(d): continue
    fs=sorted(os.listdir(d))
    print(fam, fs)
    for kind in ("base","roof"):
        imgs={f.split("_")[0]:Image.open(os.path.join(d,f)).convert("RGBA") for f in fs if f.endswith(kind+".png")}
        ks=sorted(imgs)
        for i in range(len(ks)-1):
            a,b=imgs[ks[i]],imgs[ks[i+1]]
            if a.size!=b.size:
                print("  %s %s vs %s size %s %s"%(kind,ks[i],ks[i+1],a.size,b.size)); continue
            pa=a.tobytes(); pb=b.tobytes()
            diff=sum(1 for x,y in zip(pa,pb) if x!=y)
            # 平均色差
            n=len(pa)
            tot=abs(sum(pa)-sum(pb))/n
            print("  %s %s vs %s: diffbytes=%.2f%% mean|delta|=%.2f"%(kind,ks[i],ks[i+1],100.0*diff/n,tot))
