import sys
sys.stdout.reconfigure(encoding="utf-8")
s=open("scripts/camera_rig.gd",encoding="utf-8").read()
i=s.find("clampf(maxf")
print(repr(s[i-80:i+90]))
