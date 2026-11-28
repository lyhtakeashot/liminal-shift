# -*- coding: utf-8 -*-
"""Normalize .tscn: drop unique_id=... from [node] lines, for semantic diff."""
import re, io, sys, os, subprocess
norm = lambda s: re.sub(r" unique_id=\d+", "", s)
if len(sys.argv) >= 4 and sys.argv[1] == "--git-vs-work":
    # git show HEAD:path vs worktree
    for path in sys.argv[2:]:
        g = subprocess.run(["git", "show", "HEAD:" + path], capture_output=True, text=True, encoding="utf-8").stdout
        w = io.open(path, encoding="utf-8").read()
        gn, wn = norm(g), norm(w)
        print("%s : raw_equal=%s normalized_equal=%s" % (path, g == w, gn == wn))
        if gn != wn:
            gl, wl = gn.splitlines(), wn.splitlines()
            for i, (a, b) in enumerate(zip(gl, wl), 1):
                if a != b:
                    print("  first diff line %d:" % i)
                    print("  HEAD: %s" % a[:180])
                    print("  WORK: %s" % b[:180])
                    break
else:
    for path in sys.argv[1:]:
        s = io.open(path, encoding="utf-8").read()
        io.open(path + ".norm", "w", encoding="utf-8").write(norm(s))
