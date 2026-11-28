# -*- coding: utf-8 -*-
import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
h=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
print("top keys:", list(h)[:10] if isinstance(h,dict) else type(h))
def walk(o,depth=0):
    if isinstance(o,dict):
        for k,v in list(o.items())[:6]:
            print("  "*depth, k, type(v).__name__, (v if not isinstance(v,(dict,list)) else ""))
            if isinstance(v,(dict,list)) and depth<2: walk(v,depth+1)
    elif isinstance(o,list) and o:
        print("  "*depth,"list len",len(o))
        walk(o[0],depth+1)
walk(h)
