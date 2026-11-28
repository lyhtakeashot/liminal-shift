# -*- coding: utf-8 -*-
"""Restore four non-a4 world scenes to HEAD bytes (rebake produced only unique_id noise there)."""
import subprocess, hashlib, io
paths = [
    "scenes/world/world_a1_1926.tscn",
    "scenes/world/world_a2_1951.tscn",
    "scenes/world/world_a3_1976.tscn",
    "scenes/world/world_a5_2026.tscn",
]
log = []
for p in paths:
    r = subprocess.run(["git", "show", "HEAD:" + p], capture_output=True)
    if r.returncode != 0:
        raise SystemExit("git show failed: " + p + " " + r.stderr[:200].decode("utf-8", "replace"))
    open(p, "wb").write(r.stdout)
    h = hashlib.sha256(r.stdout).hexdigest()[:12]
    log.append("%s restored bytes=%d sha=%s" % (p, len(r.stdout), h))
open("lab/_v6_restore_log.txt", "w", encoding="utf-8").write("\n".join(log) + "\n")
print("OK")
