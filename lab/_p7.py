import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_hero_edit.py"
t=open(p,encoding="utf-8").read()

# w3 换成深青灰粗布，和 m2 的灰长衫区分开
t=t.replace('''def w3():
    im = load_hero()
    cloth_tint(im, range(13, 25), (155, 155, 152), (61, 61, 60))''',
'''def w3():
    im = load_hero()
    cloth_tint(im, range(13, 25), (128, 142, 134), (46, 58, 54))
    cloth_tint(im, range(25, 30), (96, 108, 102), (40, 50, 46))''')

# 头巾：把顶部两行压平，读起来像布不像头发
t=t.replace('''    for x in range(19, 23):
        put(im, x, 16, (96, 94, 88))''',
'''    for x in range(19, 23):
        put(im, x, 16, (96, 94, 88))
    for y in range(0, 3):
        for x in range(11, 21):
            c = px[x, 3]
            if c[3] > 0:
                put(im, x, y, (150, 148, 140) if y == 0 else (128, 126, 119))''')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("ok")
