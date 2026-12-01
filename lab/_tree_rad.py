import json, sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
raw=open(p,"rb").read()
d=json.loads(raw.decode("utf-8"))
assert json.dumps(d,ensure_ascii=False,indent=2).encode("utf-8")==raw, "round-trip mismatch"
want={"a3_1976":112,"a4_2001":128,"a5_2026":144}
n=0
for fr in d["frames"]:
    if fr["id"] in want:
        for s in fr["shapes"]:
            if "槐" in str(s.get("label","")):
                s["radius"]=want[fr["id"]]; n+=1
                print(fr["id"],"radius ->",s["radius"])
assert n==3, n
open(p,"wb").write(json.dumps(d,ensure_ascii=False,indent=2).encode("utf-8"))
print("written")
