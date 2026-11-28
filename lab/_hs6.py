# -*- coding: utf-8 -*-
import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
h=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
for e in h:
    lot=e.get("lot") or [0,0,0,0]
    print("%-12s lot gx %3d-%3d gy %3d-%3d  %s" % (e["id"], lot[0]//S,(lot[0]+lot[2])//S, lot[1]//S,(lot[1]+lot[3])//S, e.get("name","")[:18]))
