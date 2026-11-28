import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_npc_shot2.gd"
t=open(p,encoding="utf-8").read()
old='	main.tl.char_pos = Vector2(2048, 800)\n	await _wait(0.4)\n'
new='	main.tl.char_pos = Vector2(2048, 800)\n	# 预热：在主循环之外先把贴图 load 进缓存，看 _draw() 里 load() 是不是元凶\n	for nid in ["w1", "w2", "m1", "m2", "w3", "m3"]:\n		var pp := "res://assets/npc/%s.png" % nid\n		if ResourceLoader.exists(pp):\n			var tt: Texture2D = load(pp)\n			print("WARM ", nid, " ", tt.get_size())\n	await _wait(0.4)\n'
assert t.count(old)==1
open(p,"w",encoding="utf-8",newline="\n").write(t.replace(old,new))
print("patched shot2")
