import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/evidence_archive.gd"
s=io.open(p,encoding="utf-8").read()
s=s.replace('var name := String(e.get("name", ""))','var name := _name_en(String(e.get("name", "")))',1)
s=s.replace('draw_string(font, Vector2(x, y + 12.0 * UI), String(e.get("name", "")),',
            'draw_string(font, Vector2(x, y + 12.0 * UI), _name_en(String(e.get("name", ""))),',1)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("ok")
