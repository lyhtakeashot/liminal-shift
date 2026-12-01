import sys, json
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(open("data/frames.json", encoding="utf-8"))
fr = d["frames"][4]
print("frame", fr.get("id"))
for i, s in enumerate(fr["shapes"]):
    lab = s.get("label","")
    kind = s.get("kind","")
    pts = s.get("points") or []
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    bb = (min(xs), min(ys), max(xs), max(ys)) if pts else None
    if ("路" in lab) or ("岛" in lab) or kind in ("rect",) and "路" in lab:
        print(i, kind, repr(lab), "solid",s.get("solid"), "pts",len(pts), "bbox",bb)
print("---- rects with 路/缘/牙")
for i, s in enumerate(fr["shapes"]):
    lab = s.get("label","")
    if any(k in lab for k in ["缘","牙"," curb", "边"]):
        print(i, s.get("kind"), repr(lab), s.get("rect"), "solid", s.get("solid"))
