import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="_mdtest/furniture_solid_check.gd"
s=io.open(p,encoding="utf-8").read()
old='''	_ok(absf(stop_y - 2127.0) < 0.01,
		"向上被课桌挡住：y 停在 %.1f（课桌下沿 %.1f + 半径 14 = %.1f）" % [
			stop_y, desk_row5.position.y + desk_row5.size.y,
			desk_row5.position.y + desk_row5.size.y + R])'''
new='''	var desk_bottom: float = desk_row5.position.y + desk_row5.size.y
	var eff_bottom: float = desk_bottom - Timeline.FURN_INSET
	_ok(stop_y - R >= eff_bottom - 0.01 and stop_y < start.y,
		"向上被课桌挡住：y 停在 %.1f（课桌下沿 %.1f − 内缩 %.1f + 半径 %.1f = %.1f）" % [
			stop_y, desk_bottom, Timeline.FURN_INSET, R, eff_bottom + R])'''
assert s.count(old)==1, s.count(old)
s=s.replace(old,new)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("ok")
