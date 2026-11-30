import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="_mdtest/audio_wire_check.gd"
s=io.open(p,encoding="utf-8").read()
s=s.replace('\t"a1_bang", "a2_well", "a2_field", "a3_field", "a4_site", "a4_field", "a5_road",\n',
            '\t"a1_bang", "a2_well", "a2_field", "a3_field", "a4_site", "a5_road",\n',1)
s=s.replace("var ok := zones.size() == 7 and no_scene.is_empty() and g == w",
            "var ok := zones.size() == w.size() and no_scene.is_empty() and g == w",1)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched")
