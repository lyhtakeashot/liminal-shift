import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"scripts/world_view.gd"
t=open(p,encoding="utf-8").read()
# 1) 撤销临时位移
t=t.replace('			var dst := Rect2(Vector2(p.x - 16.0 + 96.0, p.y - 32.0) + offset, Vector2(32.0, 32.0))\n',
            '			var dst := Rect2(Vector2(p.x - 16.0, p.y - 32.0) + offset, Vector2(32.0, 32.0))\n')
# 2) 贴图改为常驻缓存（不在 _draw() 里 load）
old='		var tex: Texture2D = load(path)\n'
new='		var tex: Texture2D = _npc_tex_cache.get(nid)\n		if tex == null:\n			tex = load(path)\n			_npc_tex_cache[nid] = tex\n'
assert t.count(old)==1
t=t.replace(old,new)
# 3) 加缓存字段
old2='var year_tint := Color(1, 1, 1, 1)\n'
new2='var year_tint := Color(1, 1, 1, 1)\n\n## NPC 贴图常驻缓存：在 _draw() 里 load() 会让资源在命令提交后被释放 ⇒ 画成白块。\nvar _npc_tex_cache := {}\n'
assert t.count(old2)==1
t=t.replace(old2,new2)
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched: npc texture cache")
