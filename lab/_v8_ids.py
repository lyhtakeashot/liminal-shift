import json
hs=json.load(open(r"_ref\houses\houses_data.json",encoding="utf-8"))
out=["ids: "+", ".join(h["id"] for h in hs)]
fr=json.load(open(r"data\frames.json",encoding="utf-8"))
for f in fr["frames"]:
    ids=[s.get("id") for s in f["shapes"] if s.get("type")=="house"]
    out.append("%s houses: %s"%(f["id"], ids))
open(r"lab\_v8_ids.txt","w",encoding="utf-8").write("\n".join(out))
