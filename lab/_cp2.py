import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_chibi_ai.py"
t=open(p,encoding="utf-8").read()
t=t.replace("HEAD_RATIO = 0.30","HEAD_RATIO = 0.32")
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("ok")
