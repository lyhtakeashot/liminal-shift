import sys,json
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
raw=open(p,encoding="utf-8").read()
FILL='''        {
          "type": "rect",
          "rect": [320, 2432, 96, 448],
          "solid": true,
          "label": "崖",
          "color": "#5d5346",
          "note": "v9 西南带与凹弧之间的填缝（gx10..12 / gy76..89）"
        },'''
n=0
def fix(block):
    global n
    if "v9 西南角凹弧" in block:
        n+=1; return FILL+"\n"+block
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
print("inserted",n)
