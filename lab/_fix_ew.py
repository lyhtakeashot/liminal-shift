import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="_mdtest/ending_wire_check.gd"
s=io.open(p,encoding="utf-8").read()

old_const = '''const BOOK_POS := {
	"a1_1926": Vector2(1648, 560),
	"a2_1951": Vector2(1712, 560),
	"a3_1976": Vector2(1712, 560),
}'''
new_const = '''const BOOK_POS := {
	"a1_1926": Vector2(1648, 560),
	"a2_1951": Vector2(1712, 560),
	"a3_1976": Vector2(1712, 560),
	"a5_2026": Vector2(1200, 2320),
}

## 每一帧「书」的身份：假本 / 真本 / 2026 的校史室旧账册。
## a1/a2 是 mill_fake（内页写着「誊清」），a3 才是 mill（真本），
## 2026 那本是周有田往来账（zhou_ledger），不是水簿，标题也不同。
const BOOK_SPEC := {
	"a1_1926": {"diary": "mill_fake", "title": "水簿"},
	"a2_1951": {"diary": "mill_fake", "title": "水簿"},
	"a3_1976": {"diary": "mill", "title": "水簿"},
	"a5_2026": {"diary": "zhou_ledger", "title": "校史室 · 旧账册"},
}'''
assert old_const in s
s = s.replace(old_const, new_const, 1)

old_ok = '''		_ok(String(found.get("title", "")) == "水簿",
			"%s 书热点标题 = 水簿（按 E 翻开的就是它）" % id)'''
new_ok = '''		var spec: Dictionary = BOOK_SPEC.get(id, {})
		_ok(String(found.get("diary", "")) == String(spec.get("diary", "?")),
			"%s 书热点 diary = %s（实际 %s）" % [id, spec.get("diary", "?"), String(found.get("diary", "(空)"))])
		_ok(String(found.get("title", "")) == String(spec.get("title", "?")),
			"%s 书热点标题 = %s（实际 %s）" % [id, spec.get("title", "?"), String(found.get("title", "(空)"))])'''
assert old_ok in s
s = s.replace(old_ok, new_ok, 1)

old_at = '''		_ok(String(got.get("title", "")) == "水簿",
			"%s 站到书格 hotspot_at() → 水簿（实际 %s）" % [id, String(got.get("title", "(空)"))])'''
new_at = '''		_ok(String(got.get("title", "")) == String(spec.get("title", "?")),
			"%s 站到书格 hotspot_at() → %s（实际 %s）" % [id, spec.get("title", "?"), String(got.get("title", "(空)"))])'''
assert old_at in s
s = s.replace(old_at, new_at, 1)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched ending_wire_check")
