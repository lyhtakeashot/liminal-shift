import sys
sys.stdout.reconfigure(encoding="utf-8")
for f in ["lab/_r_door_check.txt"]:
    for l in open(f,encoding="utf-8",errors="replace"):
        if "shen_a5" in l or "xx" in l:
            print(l.rstrip())
