import json,sys
sys.stdout.reconfigure(encoding="utf-8")
q="data/frames.json"; raw=open(q,encoding="utf-8").read(); fr=json.loads(raw)
newr={"a3_1976":140,"a4_2001":170,"a5_2026":210}
n=0
for f in fr["frames"]:
    if f["id"] in newr:
        for s in f.get("shapes",[]):
            if s.get("type")=="circle" and "槐" in str(s.get("label","")):
                s["radius"]=newr[f["id"]]; n+=1
open(q,"w",encoding="utf-8",newline="").write(json.dumps(fr,ensure_ascii=False,indent=2)+("\n" if raw.endswith("\n") else ""))
print("radii",n)
