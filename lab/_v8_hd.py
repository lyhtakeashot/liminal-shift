import io,json
p=r"_ref\houses\houses_data.json"
txt=open(p,encoding="utf-8").read()
d=json.loads(txt)
out=[]
out.append("records=%d"%len(d))
keys=set()
for h in d:
    keys |= set(h.keys())
out.append("all keys: "+", ".join(sorted(keys)))
out.append("last record keys in order: "+", ".join(d[-1].keys()))
out.append("last record id=%s"%d[-1]["id"])
out.append("zheng_a4 keys: "+", ".join(dict(next(x for x in d if x["id"]=="zheng_a4")).keys()))
out.append("zheng_a4 json:")
out.append(json.dumps(next(x for x in d if x["id"]=="zheng_a4"),ensure_ascii=False,indent=2))
out.append("tail text:")
out.append(txt[-400:])
open(r"lab\_v8_hd_out.txt","w",encoding="utf-8").write("\n".join(out))
