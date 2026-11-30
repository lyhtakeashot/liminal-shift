import sys,glob
sys.stdout.reconfigure(encoding="utf-8")
for f in ["lab/_r_door3.txt","lab/_r_yard2.txt","lab/_r_bake2.txt","lab/_r_walk2.txt"]:
    for l in open(f,encoding="utf-8",errors="replace"):
        if "DONE" in l or "xx" in l: print(f.split("_")[-1], "|", l.rstrip())
