import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="_mdtest/ending_wire_check.gd"
s=io.open(p,encoding="utf-8").read()
s=s.replace('''	_ok(book_frames.size() == 3, "只有三帧带 diary 书热点（实际 %s）" % str(book_frames))
	_ok(book_frames == ["a1_1926", "a2_1951", "a3_1976"],
		"带书热点的正好是 A1/A2/A3（实际 %s）" % str(book_frames))''',
'''	# 2026 多了「校史室 · 旧账册」（zhou_ledger），所以现在一共四帧带书。
	var want_frames: Array = BOOK_SPEC.keys()
	want_frames.sort()
	var got_frames: Array = book_frames.duplicate()
	got_frames.sort()
	_ok(got_frames.size() == want_frames.size(),
		"带 diary 书热点的帧数 = %d（实际 %s）" % [want_frames.size(), str(got_frames)])
	_ok(got_frames == want_frames,
		"带书热点的正好是 %s（实际 %s）" % [str(want_frames), str(got_frames)])''',1)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched")
