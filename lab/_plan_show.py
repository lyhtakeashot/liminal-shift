import sys,json
sys.stdout.reconfigure(encoding="utf-8")
plan=json.load(open("lab/_plan.json",encoding="utf-8-sig"))
for p in plan:
    seen=set(); uniq=[]
    for c in p["cands"]:
        k=tuple(c[:2])
        if k in seen: continue
        seen.add(k); uniq.append(c)
    print(f"{p['room'][:20]:22s} {p['reach']:3d}/{p['total']:3d}  {uniq[:8]}")
