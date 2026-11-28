import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"scripts/world_view.gd"
t=open(p,encoding="utf-8").read()
old='			var dst := Rect2(Vector2(p.x - 16.0, p.y - 32.0) + offset, Vector2(32.0, 32.0))\n'
new='			var dst := Rect2(Vector2(p.x - 16.0 + 96.0, p.y - 32.0) + offset, Vector2(32.0, 32.0))\n'
assert t.count(old)==1
open(p,"w",encoding="utf-8",newline="\n").write(t.replace(old,new))
print("patched: NPC drawn 3 tiles to the right")
