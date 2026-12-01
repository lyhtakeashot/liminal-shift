import sys
sys.stdout.reconfigure(encoding="utf-8")
raw=open("lab/_out_hdump.txt","rb").read()
print("bytes", len(raw))
txt=raw.decode("utf-8",errors="replace")
lines=txt.split("\n")
print("lines", len(lines))
for ln in lines[6:14]:
    print(repr(ln[:120]))
