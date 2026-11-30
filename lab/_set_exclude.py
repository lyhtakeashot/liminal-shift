import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="export_presets.cfg"
s=io.open(p,encoding="utf-8").read()
filt='lab/*, build/*, .godot/*, 美术资产/*, _mdtest/*, docs/*, *.md, *.py'
s=s.replace('exclude_filter=""','exclude_filter="'+filt+'"')
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print(s.count(filt))
