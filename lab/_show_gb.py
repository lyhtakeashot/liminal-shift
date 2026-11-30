import sys
sys.stdout.reconfigure(encoding="utf-8")
for f in ["lab/_r_gb2.txt","lab/_r_int2.txt"]:
    for l in open(f,encoding="utf-8",errors="replace"):
        if "REACH_MAP" in l or "RESULT" in l or "DONE" in l or "xx" in l: print(l.rstrip())
