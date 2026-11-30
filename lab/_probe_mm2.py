import json,subprocess,collections
raw=subprocess.run(["git","show","HEAD:data/frames.json"],capture_output=True,check=True).stdout
d=json.loads(raw.decode("utf-8"))
for f in d["frames"]:
    print("==",f["id"])
    for s in f["shapes"]:
        if s.get("label"):
            print("  ",s["type"],ascii(s["label"]),"solid" ,s.get("solid"),"road",s.get("road"),
                  "rect",s.get("rect") , "id",s.get("id"))
        elif s["type"] in ("polygon","circle","house"):
            print("  ",s["type"],"(no label)","solid",s.get("solid"),"id",s.get("id"),"center",s.get("center"))
    print("   hotspots:",[ (ascii(h.get("title")),h.get("pos")) for h in f.get("hotspots",[])])
