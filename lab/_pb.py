import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_npc_shot2.gd"
t=open(p,encoding="utf-8").read()
t=t.replace('	sp.position = Vector2(2144, 728)          # 世界坐标：NPC 右侧 3 格、上移 1 格\n',
            '')
t=t.replace('	main.add_child(sp)\n', '	main.world.add_child(sp)\n')
t=t.replace('	sp.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST\n',
            '	sp.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST\n	sp.position = Vector2(736, 300)\n')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched shot2b")
