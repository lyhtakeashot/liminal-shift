import re,sys,io,json
sys.stdout.reconfigure(encoding="utf-8")
for p in ("scripts/evidence_archive.gd","scripts/diary_texts.gd"):
    s=io.open(p,encoding="utf-8").read()
    lits=re.findall(r'"([^"\n]*[\u4e00-\u9fff][^"\n]*)"',s)
    uniq=[]
    for l in lits:
        if l not in uniq: uniq.append(l)
    print("==",p,len(uniq))
    for l in uniq: print("   ",l)
