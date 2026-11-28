import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
BUMPS={"SW":(13*S,76*S,14*S,14*S),"SE":(99*S,76*S,36*S,14*S)}
def ov(a,b):
    ax,ay,aw,ah=a; bx,by,bw,bh=b
    return not (bx>=ax+aw or bx+bw<=ax or by>=ay+ah or by+bh<=ay)
for f in d["frames"]:
    for name,r in BUMPS.items():
        fields=[s for s in f["shapes"] if s.get("rect") and not s.get("solid") and not s.get("label") and not s.get("type") and ov(r,s["rect"])]
        roads=[s for s in f["shapes"] if s.get("rect") and (s.get("road") or s.get("label")=="路") and ov(r,s["rect"])]
        inhot=[(h["title"],h["pos"]) for h in f["hotspots"] if r[0]<=h["pos"][0]<r[0]+r[2] and r[1]<=h["pos"][1]<r[1]+r[3]]
        print(f["id"],name,"fields",len(fields),"roads",len(roads),"hotspots",inhot)
        for s in fields: print("    field",s["rect"])
