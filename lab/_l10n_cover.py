import sys,json,re
sys.stdout.reconfigure(encoding="utf-8")
CJK=re.compile(r'[\u3400-\u9fff]')

def en_keys():
    s=open("scripts/l10n_en.gd",encoding="utf-8").read()
    return {json.loads('"%s"'%k) for k,_ in re.findall(r'"((?:[^"\\]|\\.)*)"\s*:\s*"((?:[^"\\]|\\.)*)"\s*,', s)}

def gd_strings(path):
    s=open(path,encoding="utf-8").read()
    out=[]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', s):
        try: v=json.loads('"%s"'%m.group(1))
        except Exception: continue
        if CJK.search(v): out.append(v)
    return out

keys=en_keys()
miss={}
src=[("data/frames.json",None),("scripts/house_shape.gd",None),("scripts/diary_texts.gd",None),("data/npc.json",None)]
for p,_ in src:
    import os
    if not os.path.exists(p): continue
    if p.endswith(".json"):
        d=json.load(open(p,encoding="utf-8"))
        def walk(o):
            if isinstance(o,dict):
                for v in o.values(): walk(v)
            elif isinstance(o,list):
                for v in o: walk(v)
            elif isinstance(o,str):
                if CJK.search(o): cand.append(o)
        cand=[]; walk(d)
    else:
        cand=gd_strings(p)
    bad=[c for c in cand if c not in keys]
    # 多行块按行再判
    bad2=[]
    for b in bad:
        if "\n" in b:
            if all((ln in keys) or (not CJK.search(ln)) or ln.strip()=="" for ln in b.split("\n")):
                continue
        bad2.append(b)
    miss[p]=sorted(set(bad2))
    print(f"{p}: {len(cand)} strings, missing {len(miss[p])}")
tot=sum(len(v) for v in miss.values())
print("TOTAL MISSING:", tot)
for p,v in miss.items():
    for x in v[:25]:
        print(f"  [{p}] {x[:90]}")
