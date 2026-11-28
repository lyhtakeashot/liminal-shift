# -*- coding: utf-8 -*-
"""对比 HEAD 与工作区的 data/frames.json，确认改动只落在三帧的支路路块上。"""
import io
import json
import subprocess

old = json.loads(subprocess.run(["git", "show", "HEAD:data/frames.json"],
                                capture_output=True).stdout.decode("utf-8"))
new = json.load(io.open("data/frames.json", encoding="utf-8"))


def key(s):
    return json.dumps(s, sort_keys=True, ensure_ascii=False)


for fo, fn in zip(old["frames"], new["frames"]):
    so, sn = fo.get("shapes", []), fn.get("shapes", [])
    ko, kn = [key(s) for s in so], [key(s) for s in sn]
    removed = [s for s in so if key(s) not in kn]
    added = [s for s in sn if key(s) not in ko]
    bad = [s for s in removed + added
           if not (s.get("label") == "路" and s.get("road") is True and s.get("type") == "rect")]
    order_kept = [k for k in kn if k in ko] == ko
    print(fn["id"],
          "keys_same", set(fo.keys()) == set(fn.keys()),
          "hotspots_same", key(fo.get("hotspots")) == key(fn.get("hotspots")),
          "shapes", len(so), "->", len(sn),
          "removed", len(removed), "added", len(added),
          "nonroad_change", len(bad), "order_kept", order_kept)
    for s in bad[:3]:
        print("   BAD:", s)

print("world_same", key(old.get("world")) == key(new.get("world")),
      "toplevel_same", key([k for k in old if k != "frames"]) == key([k for k in new if k != "frames"]))
print("frame_ids", [f["id"] for f in new["frames"]])