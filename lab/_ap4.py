import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_npc_grid.py"
t=open(p,encoding="utf-8-sig").read()
old='''        "head": {"a": (0x8A, 0x74, 0x3E), "b": (0xA8, 0x90, 0x50), "c": (0x6E, 0x5C, 0x30),
                 "d": (0xC0, 0xA6, 0x60), "e": (0xD0, 0xB6, 0x70), "f": (0xDC, 0xC4, 0x84),
                 "n": (0x5E, 0x4C, 0x28), "q": (0x4E, 0x3E, 0x20)},'''
new='''        # a/b/c = 短黑发（帽子底下露出来的那圈），d/e/f = 草帽色
        "head": {"a": (0x33, 0x28, 0x1C), "b": (0x45, 0x36, 0x26), "c": (0x28, 0x1E, 0x14),
                 "d": (0xC0, 0xA6, 0x60), "e": (0xD0, 0xB6, 0x70), "f": (0xE0, 0xC8, 0x88),
                 "n": (0x28, 0x1E, 0x14), "q": (0x20, 0x18, 0x10)},'''
assert old in t
t=t.replace(old,new)
t=t.replace('        for y in range(0, 5):\n            for x in range(32):\n                if g[y][x] in HAIR:\n                    g[y][x] = "d" if y < 3 else "e"',
            '        for y in range(0, 6):\n            for x in range(32):\n                if g[y][x] in HAIR:\n                    g[y][x] = "d" if y < 3 else "e"')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("m1 hat fix")
