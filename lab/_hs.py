import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    if fr["id"] in ("a4_2001","a5_2026"):
        print("==",fr["id"])
        for h in fr.get("hotspots",[]):
            print("  ",h.get("id"),h.get("pos"),h.get("title"),"reach",h.get("reach"),"diary",repr(h.get("diary","")))
        for sh in fr["shapes"]:
            if sh.get("type")=="house":
                print("   HOUSE",sh.get("id"),sh.get("pos"),sh.get("label",""))
