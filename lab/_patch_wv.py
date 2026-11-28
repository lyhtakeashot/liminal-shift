import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/world_view.gd"
s=io.open(p,encoding="utf-8").read()
a='	const BLOCK := 256.0'
b='	const BLOCK := 512.0'
if a not in s: print("MISS BLOCK"); sys.exit(1)
s=s.replace(a,b,1)
c='''PackedVector2Array([(q0 - org) / AssetDraw.TILE, (q1 - org) / AssetDraw.TILE,
								(q2 - org) / AssetDraw.TILE, (q3 - org) / AssetDraw.TILE]),'''
d='''PackedVector2Array([(q0 - org) / float(tex.get_width()), (q1 - org) / float(tex.get_width()),
								(q2 - org) / float(tex.get_width()), (q3 - org) / float(tex.get_width())]),'''
if c not in s: print("MISS UV"); sys.exit(1)
s=s.replace(c,d,1)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("world_view patched")
