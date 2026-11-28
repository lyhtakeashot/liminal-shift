import io
L=io.open(r"scripts\world_view.gd",encoding="utf-8").read().split("\n")
for i,l in enumerate(L):
    if "bnd_a1" in l:
        print("\n".join("%d| %s"%(j+1,L[j]) for j in range(i-3,i+13)))
        break
