import re
p="lab/_v60gen.py"
s=open(p,encoding="utf-8-sig").read()
s=s.replace("""        prev=pts[0][1][1]
        out.append([prev,pts[0][0]])
        for y,(a,b) in pts[1:]:
            if b!=prev:
                out.append([prev,y]); out.append([b,y]); prev=b
        out.append([prev,pts[-1][0]+1]); out.append([0,pts[-1][0]+1])""",
"""        prev=pts[0][1][1]+1
        out.append([prev,pts[0][0]])
        for y,(a,b) in pts[1:]:
            if b+1!=prev:
                out.append([prev,y]); out.append([b+1,y]); prev=b+1
        out.append([prev,pts[-1][0]+1]); out.append([0,pts[-1][0]+1])""")
open(p,"w",encoding="utf-8").write(s)
print("patch ok" if "b+1!=prev" in s else "PATCH FAILED")
