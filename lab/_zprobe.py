import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
print("top keys",list(d.keys()))
f=d["frames"][1]
print("frame keys",list(f.keys()),"shapes",len(f["shapes"]))
for i,s in enumerate(f["shapes"]):
    if "hearsay" in s or "lines" in s or s.get("label","").find("井")>=0:
        print(i,json.dumps(s,ensure_ascii=False)[:400])
