import sys,re
sys.stdout.reconfigure(encoding="utf-8")
p="docs/PROMPT-npc-art-gen.md"
t=open(p,encoding="utf-8").read()
ps=re.findall(r"^pixel art sprite.*? — ", t, re.M)
old=ps[0]
new=("chibi pixel art sprite, 16-bit era chinese rural village, muted earthy palette with muted blue and grey, "
     "limited color palette, SUPER-DEFORMED CHIBI PROPORTIONS: head about one third of total body height, "
     "three heads tall, short stubby limbs, flat cel-shaded color blocks with at most 3 tones per material, "
     "hard pixel edges, no anti-aliasing, no dithering gradients, no soft shading, no gradient, "
     "full body standing figure, three-quarter side view facing left, centered, full figure head to toe, "
     "solid pure white background, no text, no border, no ground shadow, single person only — ")
n=t.count(old)
t=t.replace(old,new)
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("replaced",n)
