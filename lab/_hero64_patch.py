import sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/player.gd"
t=open(p,encoding="utf-8").read()
t=t.replace('const HERO_SHEET := "res://美术资产/主角/Sprite-主角-Sheet.png"',
            'const HERO_SHEET := "res://美术资产/主角/Sprite-主角-Sheet-64.png"')
t=t.replace('const HERO_FRAME := 32',
            'const HERO_FRAME := 32\nconst HERO_FRAME_H := 64   # 一帧高 2 格；src.x 的步进仍是 HERO_FRAME')
t=t.replace('''	var src := Rect2(fno * HERO_FRAME, 0, HERO_FRAME, HERO_FRAME)
	var dst := Rect2(
		base.x - HERO_FRAME * 0.5,
		base.y + RADIUS - HERO_FRAME - bob,
		HERO_FRAME, HERO_FRAME)''',
'''	var src := Rect2(fno * HERO_FRAME, 0, HERO_FRAME, HERO_FRAME_H)
	var dst := Rect2(
		base.x - HERO_FRAME * 0.5,
		base.y + RADIUS - HERO_FRAME_H - bob,
		HERO_FRAME, HERO_FRAME_H)''')
t=t.replace('''			var rdst := Rect2(
				base.x - HERO_FRAME * 0.5 + off.x,
				base.y + RADIUS - HERO_FRAME - bob + off.y,
				HERO_FRAME, HERO_FRAME)''',
'''			var rdst := Rect2(
				base.x - HERO_FRAME * 0.5 + off.x,
				base.y + RADIUS - HERO_FRAME_H - bob + off.y,
				HERO_FRAME, HERO_FRAME_H)''')
t=t.replace('''			c.draw_texture_rect_region(sheet, rdst, Rect2(fno * HERO_FRAME, 0,
				HERO_FRAME, HERO_FRAME), tc)''',
'''			c.draw_texture_rect_region(sheet, rdst, Rect2(fno * HERO_FRAME, 0,
				HERO_FRAME, HERO_FRAME_H), tc)''')
t=t.replace('## 画美术精灵：一帧 32×32，**脚底对齐** position.y + RADIUS（站位不变），',
            '## 画美术精灵：一帧 32×64，**脚底对齐** position.y + RADIUS（站位不变），')
open(p,"w",encoding="utf-8",newline="\n").write(t)

p2="scripts/world_view.gd"
q=open(p2,encoding="utf-8").read()
q=q.replace('''	# 主角精灵 32×32，脚底对齐 position.y + RADIUS ⇒ 身体框 = 上探 18px
	var body := Rect2(player_pos.x - 16.0, player_pos.y - 18.0, 32.0, 32.0)''',
'''	# 主角精灵 32×64，脚底对齐 position.y + RADIUS ⇒ 身体框 = 上探 50px
	var body := Rect2(player_pos.x - 16.0, player_pos.y - 50.0, 32.0, 64.0)''')
open(p2,"w",encoding="utf-8",newline="\n").write(q)
print("patched")
