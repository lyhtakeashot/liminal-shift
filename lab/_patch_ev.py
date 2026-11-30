import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/evidence_archive.gd"
s=io.open(p,encoding="utf-8").read()

pairs=[
 ('"证物档案 · 证据清单",', 'L10nS.l10n_t("证物档案 · 证据清单"),'),
 ('var cnt := "已收集 %d 件 · %d 条观察" % [entries.size(), obs_total]',
  'var cnt := L10nS.l10n_t("已收集 %d 件 · %d 条观察") % [entries.size(), obs_total]'),
 ('var msg := "尚未收集任何证物。"', 'var msg := L10nS.l10n_t("尚未收集任何证物。")'),
 ('var msg2 := "靠近场景里的物件按 E 检视，证物会自动入档。"',
  'var msg2 := L10nS.l10n_t("靠近场景里的物件按 E 检视，证物会自动入档。")'),
 ('"已记录 %d 次观察" % obs.size()', 'L10nS.l10n_t("已记录 %d 次观察") % obs.size()'),
 ('String(e.get("name", ""))', '_name_en(String(e.get("name", "")))'),
]
for a,b in pairs:
    n=s.count(a)
    print(("ok  " if n==1 else "MISS"), n, a[:34])
    if n==1: s=s.replace(a,b,1)

# 常量与改名助手
if "const L10nS" not in s:
    s=s.replace("const HORIZONTAL", "const L10nS = preload(\"res://scripts/l10n.gd\")\n\nconst HORIZONTAL",1) \
      if "const HORIZONTAL" in s else s
    if "const L10nS" not in s:
        idx=s.index("\n\n", s.index("extends "))
        s=s[:idx]+"\n\nconst L10nS = preload(\"res://scripts/l10n.gd\")"+s[idx:]

helper='''

## 证物卡名（磨坊 · 12 / 学校 · 31 / 《水簿》这类）按语言换文。
## 只有「名 + 数字」这种有参数的走正则，其余直接查表；查不到原样返回。
func _name_en(n: String) -> String:
	if not L10nS.l10n_is_en():
		return n
	var re := RegEx.new()
	re.compile("^(磨坊|学校) · (\\\\d+)$")
	var m := re.search(n)
	if m != null:
		var base := L10nS.l10n_t(m.get_string(1) + " · %d")
		return base % int(m.get_string(2))
	return L10nS.l10n_t(n)
'''
if "_name_en" not in s.split("func _name_en")[0]:
    s=s.rstrip("\n")+"\n"+helper

io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("written")
