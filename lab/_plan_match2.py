import sys, json, subprocess, os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageChops
USER=Image.open(r"C:\Users\lyh\.dsh\attachments\v1\objects\48\48afc22a6f83f44008cb89258a70faed93578450050e4be0eabea15014523228").convert("RGB")
tmp="lab/_planmatch"; os.makedirs(tmp,exist_ok=True)
revs=subprocess.run(["git","log","--format=%h","-40"],capture_output=True,text=True).stdout.split()
res=[]
for r in revs:
    ok=True
    for f in ("lab/_map_plan.py","data/frames.json"):
        p=subprocess.run(["git","show",r+":"+f],capture_output=True)
        if p.returncode!=0: ok=False; break
        open(os.path.join(tmp,f.replace("/","_")),"wb").write(p.stdout)
    if not ok: continue
    src=open(os.path.join(tmp,"lab__map_plan.py"),encoding="utf-8-sig",errors="replace").read().lstrip("\ufeff")
    src=src.replace('json.load(open("data/frames.json",encoding="utf-8"))',
                    'json.load(open(%r,encoding="utf-8"))'%os.path.join(tmp,"data_frames.json"))
    src=src.replace('p="lab/_shots/plan_%s.png"%f["id"]','p=%r+"/plan_%%s.png"%%f["id"]'%tmp)
    try: exec(compile(src,"plan","exec"),{"__name__":"__main__"})
    except Exception as e: print("skip",r,type(e).__name__,e); continue
    fp=os.path.join(tmp,"plan_a5_2026.png")
    if not os.path.exists(fp): continue
    im=Image.open(fp).convert("RGB")
    if im.size!=USER.size: print("size",r,im.size); continue
    d=ImageChops.difference(im,USER).convert("L")
    px=sum(1 for v in d.get_flattened_data() if v>8)
    res.append((px,r))
res.sort()
for px,r in res[:6]: print("%7d px  %s"%(px,r))
print("compared:",len(res))
