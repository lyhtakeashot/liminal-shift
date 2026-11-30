import sys,re
sys.stdout.reconfigure(encoding="utf-8")
data=open("build/windows/shift.exe","rb").read()
kb="美术资产".encode()
idxs=[m.start() for m in re.finditer(re.escape(kb),data)]
print("hits",len(idxs))
for i in idxs[:12]:
    seg=data[max(0,i-60):i+60]
    print(repr(seg.decode("utf-8","replace")))
