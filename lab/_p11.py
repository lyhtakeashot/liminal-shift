import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_redo.py"
t=open(p,encoding="utf-8").read()
t=t.replace('''    c.put(6, 5, hair[0])
    c.put(9, 5, hair[0])
    for ex in (5, 9):
        c.put(ex, 6, (250, 246, 240))
        c.put(ex + 1, 6, (118, 60, 72))
        c.put(ex, 7, (236, 230, 224))
        c.put(ex + 1, 7, (148, 86, 94))''',
'''    for ex in (5, 9):
        c.put(ex, 6, (58, 42, 40))           # 眼的暗部
        c.put(ex + 1, 6, (250, 246, 240))    # 高光
        c.put(ex, 7, (92, 66, 62))''')
t=t.replace('''    c.put(7, 8, (196, 140, 124))''','''    c.put(7, 8, (176, 122, 110))''')
t=t.replace('''    c.put(7, 9, (176, 112, 100))''','''    c.put(6, 9, (150, 100, 90))
    c.put(7, 9, (150, 100, 90))''')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("ok")
