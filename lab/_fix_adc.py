import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="_mdtest/asset_draw_check.gd"
s=io.open(p,encoding="utf-8").read()
old='prop_match("跑道", 1, 1).is_empty()'
new='prop_match("绝不会存在的家具", 1, 1).is_empty()'
print("found:", s.count(old))
s=s.replace(old,new)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched")
