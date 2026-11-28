import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"
s=io.open(p,encoding="utf-8").read()
old='prop="bun+apron", apron='
new='prop="bun+apron", smooth_left={0: 6, 1: 5, 2: 4, 3: 3, 4: 3, 5: 2, 6: 2, 7: 2}, apron='
n=s.count(old)
s=s.replace(old,new)
io.open(p,"w",encoding="utf-8").write(s)
print("patched",n)
