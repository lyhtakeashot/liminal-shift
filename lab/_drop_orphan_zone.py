import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
d=json.load(open(p,encoding="utf-8"))
for f in d["frames"]:
    if f["id"]=="a4_2001":
        before=len(f.get("hearsay",[]) or [])
        f["hearsay"]=[z for z in (f.get("hearsay",[]) or []) if z.get("at")!=[4360,512]]
        print("a4_2001 zones", before, "->", len(f["hearsay"]))
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
