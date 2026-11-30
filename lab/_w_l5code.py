# -*- coding: utf-8 -*-
import io
p = "_mdtest/l10n_check.gd"
s = io.open(p, encoding="utf-8").read()

start = s.find("func _l5() -> void:")
end = s.find("# ---- 小工具 ---")
assert start > 0 and end > start

new = '''## L5 认的八套，以及**跑之前就已经红**的那几条。
## `ending_wire_check` 在 HEAD bca1423 上就是 fails=2：a5_2026 的书热点在 3f1d864 里换成了
## 「校史室 · 旧账册」，而该套件仍按旧口径找 a5 的「水簿」。在 HEAD 的干净 worktree 里复跑
## 同样是 fails=2 —— 与本任务无关的既有红。基线钉死在这里：多红一条立刻变红。
const L5_SUITES := ["greybox_check", "diary_check", "hearsay_check", "ending_wire_check",
	"npc_check", "sort_check", "asset_draw_check", "scene_bake_check"]
const L5_KNOWN_FAILS := {"ending_wire_check": 2}
const L5_KNOWN_FAIL_PREFIX := [
	"FAIL a5_2026 水簿热点在账桌北头柜格",
	"FAIL a5_2026 书热点标题 = 水簿",
]


func _l5() -> void:
	if not FileAccess.file_exists(L5_LOG):
		_ok(false, "L5a 缺 lab/_l10n_l5.txt（先跑 lab\\\\_l5.cmd）")
		return
	var f := FileAccess.open(L5_LOG, FileAccess.READ)
	var txt := f.get_as_text()
	f.close()

	# 按 `[suite]` 分段
	var blocks := {}
	var cur := ""
	for ln in txt.split("\\n"):
		var line := String(ln)
		if line.begins_with("[") and line.ends_with("]") and line.length() > 2:
			cur = line.substr(1, line.length() - 2)
			blocks[cur] = ""
		elif cur != "":
			blocks[cur] = String(blocks[cur]) + line + "\\n"

	var missing: Array = []
	var red: Array = []
	var re_done := RegEx.create_from_string("_CHECK_DONE fails=(\\\\d+)")
	for suite in L5_SUITES:
		if not blocks.has(suite):
			missing.append(suite)
			continue
		var body := String(blocks[suite])
		if suite == "greybox_check":
			# 这套不打 _CHECK_DONE，只认它的结论行
			if not body.contains("REACH_OK=true") or not body.contains("EXIT_greybox_check=0"):
				red.append("greybox_check: REACH_OK 不是 true")
			continue
		var m := re_done.search(body)
		if m == null:
			red.append("%s: 没有 _CHECK_DONE 行" % suite)
			continue
		var fails := int(m.get_string(1))
		var want := int(L5_KNOWN_FAILS.get(suite, 0))
		if fails != want:
			red.append("%s: fails=%d（基线 %d）" % [suite, fails, want])
		var seen := 0
		for ln2 in body.split("\\n"):
			var l2 := String(ln2)
			if not l2.begins_with("FAIL "):
				continue
			seen += 1
			var known := false
			for k in L5_KNOWN_FAIL_PREFIX:
				if l2.begins_with(k):
					known = true
			if not known:
				red.append("%s: 非基线红 %s" % [suite, l2])
		if seen != want:
			red.append("%s: FAIL 行 %d 条（基线 %d 条）" % [suite, seen, want])

	_ok(missing.is_empty(), "L5a 八套回归都跑到了（缺 %d 套）" % missing.size())
	_ok(red.is_empty(), "L5b 回归与基线一致（新红 %d 条）" % red.size())
	_ok(txt.contains("standable=9665"), "L5c 几何基线 standable=9665 未变")
	_ok(txt.contains("to_a5=8177"), "L5d 几何基线 to_a5=8177 未变")
	_ok(txt.contains("blocked_at_step=[145,155,793,395]"),
		"L5e 几何基线 blocked_at_step=[145,155,793,395] 未变")
	for m2 in missing:
		report.append("L5 缺 | %s" % m2)
	for r in red:
		report.append("L5 红 | %s" % r)


'''
s = s[:start] + new + s[end:]
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("L5 rewritten")
