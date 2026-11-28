import sys,json,re
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
raw=open(p,encoding="utf-8").read()
# v8b 西南块：左边缘 416(gx13) -> 320(gx10)，补掉 gx10..12 的 3 格空洞
n=0
def fix(block):
    global n
    if "v8b 西南角加厚" in block:
        b2=block.replace("[416, ","[320, ").replace("西 13..26","西 10..26")
        n+=1; return b2
    return block
res=[];idx=0
while True:
    i=raw.find("\n        {",idx)
    if i<0: res.append(raw[idx:]);break
    j=raw.find("\n        }",i)
    res.append(raw[idx:i]);res.append(fix(raw[i:j+len("\n        }")]))
    idx=j+len("\n        }")
raw="".join(res)
json.loads(raw)
open(p,"w",encoding="utf-8",newline="\n").write(raw)
print("patched blocks:",n)
