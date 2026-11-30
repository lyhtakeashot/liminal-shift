import json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
raw = subprocess.run(["git", "show", "HEAD:data/frames.json"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
fr = json.loads(raw)
houses = json.loads((ROOT / "_ref/houses/houses_data.json").read_text(encoding="utf-8"))
by_id = {h["id"]: h for h in houses}
print("=== hotspot titles per frame ===")
for f in fr["frames"]:
    ts = [hs.get("title", "") for hs in f.get("hotspots", [])]
    print(f["id"], "|", " || ".join(ts))
print()
print("=== house names (full / short) per frame ===")
for f in fr["frames"]:
    for sh in f["shapes"]:
        if sh.get("type") == "house":
            hid = sh.get("id")
            h = by_id.get(hid, {})
            nm = h.get("name", "?")
            print(f["id"], hid, "|", nm, "|", nm.split("·")[0].strip())

# EN table
en_src = (ROOT / "scripts/l10n_en.gd").read_text(encoding="utf-8")
print()
print("=== EN table hits ===")
need = set()
for f in fr["frames"]:
    for hs in f.get("hotspots", []):
        need.add(hs.get("title", ""))
    for sh in f["shapes"]:
        if sh.get("type") == "house":
            nm = by_id.get(sh.get("id"), {}).get("name", "")
            need.add(nm)
            need.add(nm.split("·")[0].strip())
for k in sorted(need):
    hit = ('"%s"' % k) in en_src
    print(("HIT " if hit else "MISS"), k)