import sys,re
sys.stdout.reconfigure(encoding="utf-8")
t=open("docs/PROMPT-npc-art-gen.md",encoding="utf-8").read()
ps=re.findall(r"^pixel art sprite.*?—", t, re.M)
print("count",len(ps))
for i,p in enumerate(ps): print(i,"|",p[:120])
