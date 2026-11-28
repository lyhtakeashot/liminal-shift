import sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/camera_rig.gd"
s=open(p,encoding="utf-8").read()
old="\n\tc.y = clampf(maxf("
new="\n\t\tc.y = clampf(maxf("
assert old in s
open(p,"w",encoding="utf-8",newline="\n").write(s.replace(old,new,1))
print("ok")
