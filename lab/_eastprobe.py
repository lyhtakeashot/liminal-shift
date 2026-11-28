import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
S=32
for s in fr["shapes"]:
    n=str(s.get("note",""))
    if n.startswith("v39") or n.startswith("v25") or "隧道" in str(s.get("label","")):
        pts=s["points"]; xs=[p[0]//S for p in pts]; ys=[p[1]//S for p in pts]
        print(f'{n or s.get("label"):26s} {s.get("label"):4s} x={min(xs)}..{max(xs)} y={min(ys)}..{max(ys)} pts={len(pts)}')
# per-row min gx of cliffs (label 崖) for rows 40..62
rows={}
for s in fr["shapes"]:
    if s.get("label")!="崖" or s.get("type") not in ("polygon",): continue
    xs=[p[0]/S for p in s["points"]]; ys=[p[1]/S for p in s["points"]]
    for gy in range(40,62):
        pass
print("---- east band polygon ranges ----")
for s in fr["shapes"]:
    if s.get("label")!="崖": continue
    xs=[p[0]/S for p in s["points"]]; ys=[p[1]/S for p in s["points"]]
    if min(xs)>100 and min(ys)<60<max(ys):
        print(f'  x={min(xs):.0f}..{max(xs):.0f} y={min(ys):.0f}..{max(ys):.0f} pts={len(s["points"])} note={s.get("note","")}')
