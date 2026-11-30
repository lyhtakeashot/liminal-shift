import sys,json
sys.stdout.reconfigure(encoding="utf-8")
p="_ref/houses/houses_data.json"
raw=open(p,encoding="utf-8").read()
hs=json.loads(raw)
idx={h["id"]:h for h in hs}
picks=[("shen_a5","牌位",0),("shen_a5","书桌",0),("shen_a5","双人床",0),("shen_a5","酒坛",0),("shen_a5","货架",0),
       ("shen_a1","祖宗牌位",0),("shen_a1","书桌",0),("shen_a1","灶台",0),
       ("zheng_a4","彩电柜",0),("zheng_a4","书桌",0),("zheng_a4","储物柜",0),
       ("lu_a2","八仙桌",0),("lu_a2","灶台",0)]
for hid,name,k in picks:
    lst=[f for f in idx[hid]["furniture"] if f.get("name")==name]
    assert len(lst)>k, (hid,name,len(lst))
    f=lst[k]
    f["clue"]=True
    print(f"{hid:10s} {name:6s} rect={f['rect']} clue->True")
out=json.dumps(hs,ensure_ascii=False,indent=2)
open(p,"w",encoding="utf-8",newline="").write(out)
print("written", len(out))
