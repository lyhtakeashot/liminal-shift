import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/asset_draw.gd"
s=io.open(p,encoding="utf-8").read()
old='''const CLIFF_VARS := [
	"assets/village/scene/cliff_rock_v1.png",
	"assets/village/scene/cliff_rock_v2.png",
	"assets/village/scene/cliff_rock_v3.png",
	"assets/village/scene/cliff_rock_v4.png",'''
if old not in s:
    print("PATTERN MISS"); sys.exit(1)
new='''const CLIFF_VARS := [
	"assets/village/scene/cliff_crag.png",'''
s=s.replace(old,new)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("asset_draw patched")
