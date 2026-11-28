import sys
sys.stdout.reconfigure(encoding="utf-8")
p="docs/剩余工作流程表.md"
t=open(p,encoding="utf-8").read()
old="任务书**待写**（lead 现写 `docs/PROMPT-audio-wire-exec.md`）"
new="任务书 ✔ `docs/PROMPT-audio-wire-exec.md`（v1 2026-11-27 15:40 签发）"
print("found", t.count(old))
t=t.replace(old,new)
open(p,"w",encoding="utf-8",newline="\n").write(t)
