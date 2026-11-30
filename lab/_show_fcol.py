import sys
sys.stdout.reconfigure(encoding="utf-8")
for l in open("lab/_out_fcol.txt",encoding="utf-8",errors="replace"):
    if l.startswith("y=") or "DONE" in l or "ERROR" in l: print(l.rstrip())
