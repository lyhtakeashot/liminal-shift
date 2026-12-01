import sys,json,re,collections
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/l10n_en.gd"
lines=open(p,encoding="utf-8").read().split("\n")
seen={}
out=[]
dropped=[]
for idx,ln in enumerate(lines,1):
    m=re.match(r'\t"((?:[^"\\]|\\.)*)"\s*:', ln)
    if m:
        k=m.group(1)
        if k in seen:
            dropped.append((seen[k], idx, k)); continue
        seen[k]=idx
    out.append(ln)
open(p,"w",encoding="utf-8",newline="").write("\n".join(out))
print("dropped dups:", len(dropped))
for a,b,k in dropped[:5]: print(f"  line {a} kept, {b} dropped: {k[:40]}")
print("entries:", len(seen))
