import io,re
p=r"lab/_npc_era.py"
s=io.open(p,encoding="utf-8").read()
old="smooth_left={0: 6, 1: 5, 2: 4, 3: 3, 4: 3, 5: 2, 6: 2, 7: 2}"
new="smooth_left={0: 6, 1: 5, 2: 4, 3: 3, 4: 3, 5: 2, 6: 2, 7: 2}, cut_top=3"
n=s.count(old); s=s.replace(old,new)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched",n)
