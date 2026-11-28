import io
p=r"lab/_npc_era.py"
s=io.open(p,encoding="utf-8").read()
s=s.replace(", cut_top=3", "")
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("cut_top removed")
