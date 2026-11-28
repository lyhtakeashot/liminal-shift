import sys
sys.stdout.reconfigure(encoding="utf-8")
src=open("lab/_v10d.py",encoding="utf-8").read()
src=src.replace("if (gx,gy) in grown or (gx,gy) in road or (gx,gy) in prot: continue",
                "if (gx,gy) in grown: continue")
open("lab/_v10e.py","w",encoding="utf-8").write(src)
print("ok")
