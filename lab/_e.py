# -*- coding: utf-8 -*-
import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    for s in f["shapes"]:
        if s.get("type")=="house" and str(s.get("id","")).startswith("empty"):
            print(f["id"], s["id"], "pos gx", s["pos"][0]//S, "gy", s["pos"][1]//S)
