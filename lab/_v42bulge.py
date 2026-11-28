import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
# east bulge: smooth taper into the mouth; rows 42..49 and 54..61
UP={42:137,43:137,44:136,45:136,46:135,47:135,48:134,49:134}
DN={54:134,55:134,56:135,57:135,58:136,59:136,60:137,61:137}
def taper(rows, xmax=150):
    pts=[]
    for r in sorted(rows):
        e=rows[r]
        for p in ((e,r),(e,r+1)):
            if not pts or pts[-1]!=p: pts.append(p)
    pts.append((xmax, max(rows)+1))
    pts.append((xmax, min(rows)))
    return [[int(x*S),int(y*S)] for x,y in pts]
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if not str(s.get("note","")).startswith("v41 jamb")]
    fr["shapes"].append({"type":"polygon","label":"崖","color":"#8f8f8f","solid":True,
        "note":"v42 bulge east up","points":taper(UP)})
    fr["shapes"].append({"type":"polygon","label":"崖","color":"#8f8f8f","solid":True,
        "note":"v42 bulge east dn","points":taper(DN)})
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("east bulge tapered 42..49 / 54..61, peak 134 (2 cells)")
