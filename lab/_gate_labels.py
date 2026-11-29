import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/world_view.gd"
s=io.open(p,encoding="utf-8").read()
old='''func _draw_label(text: String, at: Vector2, bg: Color) -> void:
	var lum := bg.get_luminance()'''
assert s.count(old)==1, s.count(old)
new='''func _draw_label(text: String, at: Vector2, bg: Color) -> void:
	# 调试用的名字浮字：正式包里一律不画（室内 offset 恒为 0，会把家具/房屋名糊在画面上）
	if not SHOW_DEBUG_LABELS:
		return
	var lum := bg.get_luminance()'''
s=s.replace(old,new)
anchor='const FONT_SIZE := '
i=s.find(anchor)
assert i>0
s=s[:i]+'const SHOW_DEBUG_LABELS := false\n'+s[i:]
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("labels gated")
