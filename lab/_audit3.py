import sys,re,json
sys.stdout.reconfigure(encoding="utf-8")
s=open("scripts/house_shape.gd",encoding="utf-8").read()
start=s.index("const CLUE_TEXTS")
end=s.index("\n}\n", start)
blk=s[start:end]
cur=None
n=0
for line in blk.split("\n"):
    m=re.match(r'\t"([^"]+)":\s*\{', line)
    if m: cur=m.group(1); print("\n["+cur+"]"); continue
    m=re.match(r'\t\t"([^"]+)":\s*"(.*)",\s*$', line)
    if m:
        n+=1
        print("  ·", m.group(1), "::", m.group(2)[:80])
print("\nTOTAL CLUE TEXTS:", n)
