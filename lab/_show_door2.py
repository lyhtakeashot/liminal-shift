import sys
sys.stdout.reconfigure(encoding="utf-8")
for l in open("lab/_r_door2.txt",encoding="utf-8",errors="replace"):
    if "xx" in l or "DONE" in l or "shen_a5" in l: print(l.rstrip())
