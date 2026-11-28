import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
s=s.replace('ramp(*desat(d["skin"]))','ramp(*desat(d["skin"], 0.34))')
s=s.replace('ramp(*desat(d["skin_hi"], 0.2))','ramp(*desat(d["skin_hi"], 0.30))')
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
