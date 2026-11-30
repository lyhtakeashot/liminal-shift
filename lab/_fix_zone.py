import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
d=json.load(open(p,encoding="utf-8"))
FIX={"a2_1951":[4352,512],"a3_1976":[4352,512]}
for f in d["frames"]:
    if f["id"] in FIX:
        for z in f.get("hearsay",[]) or []:
            if z["at"]==FIX[f["id"]]:
                z["at"]=[4160,512]
                print(f"{f['id']} zone moved -> [4160,512]")
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
