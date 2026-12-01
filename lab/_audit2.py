import sys,json,re
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))
frames=fr["frames"] if isinstance(fr,dict) else fr
print("=== 固定检视点 ===")
for f in frames:
    hs=f.get("hotspots") or []
    print(f"\n[{f.get('id')}] {len(hs)} 条")
    for h in hs:
        print("  ·", h.get("title"), "::", (h.get("text") or "")[:90])
