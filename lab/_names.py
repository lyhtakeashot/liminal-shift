import sys,re,os
sys.stdout.reconfigure(encoding="utf-8")
for p in ["docs/story.md"]:
    if not os.path.exists(p): print("missing",p); continue
    t=open(p,encoding="utf-8").read()
    for name in ["陆万山","陆敬之","方师傅","石匠","周有田","沈明远","沈建国"]:
        hits=[m.start() for m in re.finditer(name,t)]
        print(f"\n== {name} ({len(hits)} hits)")
        for h in hits[:2]:
            print("   ...", t[max(0,h-90):h+110].replace("\n"," "))
