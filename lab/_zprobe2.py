import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
n=0
for f in d["frames"]:
    h=f.get("hearsay") or []
    if h:
        print(f["id"],len(h),json.dumps(h[0],ensure_ascii=False)[:260])
        n+=len(h)
print("total zones",n)
