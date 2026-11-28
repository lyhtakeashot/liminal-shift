import sys
sys.stdout.reconfigure(encoding="utf-8")
s=open("lab/_v10f.py",encoding="utf-8").read()
s=s.replace("R=7.0","R=9.0")
s=s.replace("""            if (gx-13)**2+(gy-90)**2<=R*R: continue
            if (gx-136)**2+(gy-90)**2<=R*R: continue""",
"""            if gx>=13 and gy>=90 and (gx-13)**2+(gy-90)**2<=R*R: continue
            if gx<=136 and gy>=90 and (gx-136)**2+(gy-90)**2<=R*R: continue""")
open("lab/_v10g.py","w",encoding="utf-8").write(s)
print("quarter-notch patch written")
