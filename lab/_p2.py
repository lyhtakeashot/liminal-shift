import sys, re
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=open(p,encoding="utf-8").read()
s=s.replace("if q[3] > 0 and q[:3] not in SKIN_ALL:","if q[3] > 0 and q[:3] not in SKIN_FAMILY:")
open(p,"w",encoding="utf-8",newline="").write(s)
print(s.count("q[:3] not in SKIN_FAMILY"))
