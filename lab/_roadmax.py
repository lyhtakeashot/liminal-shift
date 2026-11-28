import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8")); S=32
def road_max_rect(fr):
    mx=0
    for s in fr["shapes"]:
        if "路" in str(s.get("label","")) and s.get("type")=="rect":
            r=s["rect"]; mx=max(mx,(r[0]+max(r[2],0))//S)
        elif "路" in str(s.get("label","")):
            mx=max(mx,max(p[0] for p in s["points"])//S)
    return mx
for fr in d["frames"]:
    print(fr["id"],"最东路面到 gx",road_max_rect(fr))
