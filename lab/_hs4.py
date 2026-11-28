# -*- coding: utf-8 -*-
import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
for fi in (0,4):
    f=d["frames"][fi]
    print("== ", f["id"])
    for s in f["shapes"]:
        if s.get("type")=="house":
            print(json.dumps(s, ensure_ascii=False))
            break
