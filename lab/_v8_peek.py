import io
t=io.open(r"data\frames.json",encoding="utf-8").read().split("\n")
for i,l in enumerate(t):
    if "bnd_" in l:
        print("\n".join("%d| %s"%(j+1,t[j]) for j in range(i-6,i+9)))
        break
