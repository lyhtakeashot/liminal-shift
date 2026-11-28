import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32; P="data/frames.json"
d=json.load(open(P,encoding="utf-8"))
CELLS=[(133,48),(133,49),(133,54),(133,55),(134,48),(134,49),(134,54),(134,55)]
for fr in d["frames"]:
    if fr["id"]=="a5_2026": continue
    have={(int(p[0]//S),int(p[1]//S)) for s in fr["shapes"] if s.get("label")=="隧道" for p in s["points"]}
    for cx,cy in CELLS:
        if (cx,cy) in have: continue
        fr["shapes"].append({"type":"polygon","label":"隧道","color":"#00000000",
            "solid":True,"note":"v30 jamb ghost","points":[[cx*S,cy*S],[(cx+1)*S,cy*S],[(cx+1)*S,(cy+1)*S],[cx*S,(cy+1)*S]]})
    print(fr["id"],"ghosts now",sum(1 for s in fr["shapes"] if s.get("label")=="隧道"))
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ok")
