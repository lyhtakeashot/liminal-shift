import json
a=json.load(open("lab/_frames_before_v4.json",encoding="utf-8"))
b=json.load(open("data/frames.json",encoding="utf-8"))
def strip(d):
    d=json.loads(json.dumps(d))
    for f in d["frames"]:
        f.pop("shapes",None)
    return d
print("non-shape equal:", strip(a)==strip(b))
for fa,fb in zip(a["frames"],b["frames"]):
    print(fa["id"], "shapes %d -> %d"%(len(fa["shapes"]),len(fb["shapes"])),
          "| kept=%d"%len([s for s in fb["shapes"] if not str(s.get("note","")).startswith("v4")]),
          "| v4=%d"%len([s for s in fb["shapes"] if str(s.get("note","")).startswith("v4")]),
          "| v3left=%d"%len([s for s in fb["shapes"] if str(s.get("label","")) in ("崖","坡肩","围栏","空房") and not str(s.get("note","")).startswith("v4")]))
print("top keys:", list(b.keys()))
