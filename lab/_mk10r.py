import sys
sys.stdout.reconfigure(encoding="utf-8")
s=open("lab/_v10g.py",encoding="utf-8").read()
s=s.replace("""            if gx>=13 and gy>=90 and (gx-13)**2+(gy-90)**2<=R*R: continue
            if gx<=136 and gy>=90 and (gx-136)**2+(gy-90)**2<=R*R: continue""",
"""            pass  # 直角版：不做任何弧口切割""")
open("lab/_v10right.py","w",encoding="utf-8").write(s)
print("right-angle variant written")
