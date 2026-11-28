import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=io.open(p,encoding="utf-8").read()
s=s.replace("if q[3] == 0 or not hair_mask[x, r]:","if q[3] == 0 or (x, r) not in hair_mask:",1)
io.open(p,"w",encoding="utf-8",newline="").write(s); print("ok")
