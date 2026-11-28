import json,sys,subprocess
sys.stdout.reconfigure(encoding="utf-8")
old=json.loads(subprocess.run(["git","show","HEAD:data/frames.json"],capture_output=True,text=True,encoding="utf-8").stdout)
new=json.load(open("data/frames.json",encoding="utf-8"))
def cliffs(d):
    out={}
    for fr in d["frames"]:
        out[fr["id"]]=[[tuple(p) for p in s["points"]] for s in fr["shapes"] if s.get("label")=="崖"]
    return out
a=cliffs(old); b=cliffs(new)
for k in a:
    if a[k]==b[k]: print(k,"崖体 == HEAD（一致）")
    else:
        print(k,"崖体 != HEAD  <-- 变了")
        for i,(x,y) in enumerate(zip(a[k],b[k])):
            if x!=y: print("   第%d块: HEAD %d 点 / 现在 %d 点"%(i,len(x),len(y)))
