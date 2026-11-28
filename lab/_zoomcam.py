import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"scripts/camera_rig.gd"
t=open(p,encoding="utf-8-sig").read()
t=t.replace('const FOLLOW := 9.0','const ZOOM := 2.0\nconst FOLLOW := 9.0')
t=t.replace('target = _clamp(target_pos - VIEWPORT * 0.5)','target = _clamp(target_pos - VIEWPORT / ZOOM * 0.5)')
t=t.replace('var max_off := (world_size - VIEWPORT).max(Vector2.ZERO)','var max_off := (world_size - VIEWPORT / ZOOM).max(Vector2.ZERO)')
t=t.replace('func _apply() -> void:\n\tposition = -offset.floor()','func _apply() -> void:\n\tscale = Vector2(ZOOM, ZOOM)\n\tposition = -offset.floor()')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("zoom patched")
