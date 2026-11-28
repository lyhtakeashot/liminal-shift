import sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/asset_draw.gd"
s=open(p,encoding="utf-8").read()
old='''const CLIFF_VARS := [
	"assets/village/scene/cliff_crag.png",'''
new='''const CLIFF_VARS := [
	"assets/village/scene/cliff_rock_v1.png",
	"assets/village/scene/cliff_rock_v2.png",
	"assets/village/scene/cliff_rock_v3.png",
	"assets/village/scene/cliff_rock_v4.png",'''
assert old in s, s[s.find("CLIFF_VARS"):s.find("CLIFF_VARS")+200]
open(p,"w",encoding="utf-8",newline="\n").write(s.replace(old,new,1))
print("patched CLIFF_VARS")
