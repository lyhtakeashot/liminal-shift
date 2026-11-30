import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/player.gd"
s=io.open(p,encoding="utf-8").read()
s=s.replace('const HERO_SHEET := "res://美术资产/主角/Sprite-主角-Sheet-64.png"',
            'const HERO_SHEET := "res://assets/player/hero_sheet_64.png"')
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
p2="scripts/title_screen.gd"
t=io.open(p2,encoding="utf-8").read()
t=t.replace('const GAME_TITLE := "SHIFT · 换班"','const GAME_TITLE := "SHIFT · 阈限迁移"')
io.open(p2,"w",encoding="utf-8",newline="\n").write(t)
print("player:",s.count("res://assets/player/hero_sheet_64.png"),"title:",t.count("阈限迁移"))
