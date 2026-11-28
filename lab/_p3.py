import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_era.py"; s=open(p,encoding="utf-8").read()
old="""    low_collar(out, n4, cloth, d)
    redress(out, n4, cloth)
    return out"""
new="""    low_collar(out, n4, cloth, d)
    redress(out, n4, cloth)
    dehorn(out)
    return out"""
assert old in s
s=s.replace(old,new)
open(p,"w",encoding="utf-8",newline="").write(s)
print("patched")
