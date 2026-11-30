import sys
sys.stdout.reconfigure(encoding="utf-8")
for f in ["lab/_v_furn.txt","lab/_v_hart.txt","lab/_v_ad.txt","lab/_v_sb.txt"]:
    for l in open(f,encoding="utf-8",errors="replace"):
        if "DONE" in l or "xx" in l: print(l.rstrip())
