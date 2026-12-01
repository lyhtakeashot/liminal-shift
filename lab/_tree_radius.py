import json,sys
sys.stdout.reconfigure(encoding="utf-8")
q="data/frames.json"; raw=open(q,encoding="utf-8").read(); fr=json.loads(raw)
newr={"a3_1976":176,"a4_2001":240,"a5_2026":340}
n=0
for f in fr["frames"]:
    if f["id"] in newr:
        for s in f.get("shapes",[]):
            if s.get("type")=="circle" and "槐" in str(s.get("label","")):
                s["radius"]=newr[f["id"]]; n+=1
print("radii set",n)
open(q,"w",encoding="utf-8",newline="").write(json.dumps(fr,ensure_ascii=False,indent=2)+("\n" if raw.endswith("\n") else ""))
