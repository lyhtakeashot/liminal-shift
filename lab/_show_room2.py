import sys,json
sys.stdout.reconfigure(encoding="utf-8")
lines=[l for l in open("lab/_out_room2.txt",encoding="utf-8",errors="replace").read().split("\n") if l.startswith(("REACHABLE=","ROOM "))]
for l in lines: print(l)
