import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_npc_v3.py"
t=open(p,encoding="utf-8").read()

t=t.replace('''    "w1": dict(trousers="split", head="scarf", extra="none"),
    "w2": dict(trousers="split", head="bun", extra="none"),''','''    "w1": dict(trousers="split", head="scarf", extra="apron"),
    "w2": dict(trousers="split", head="bun", extra="apron"),''')

# 头巾加一条包到下巴的勒带，否则看着还是"白头发"
t=t.replace('''        for y in range(6, 10):
            for x in range(7, 10):
                put(im, x, y, scarf_d if y == 6 else scarf_m)''','''        for y in range(6, 10):
            for x in range(7, 10):
                put(im, x, y, scarf_d if y == 6 else scarf_m)
        for x in range(11, 21):          # 包到下巴的勒带：这一笔才让它读成头巾
            put(im, x, 13, scarf_d)''')

# 围裙：梯形 + 暗边，只盖下半身，别再糊一块砖
t=t.replace('''    elif e == "apron":
        ap_hi = (196, 186, 160)
        ap_lo = (150, 140, 116)
        for y in range(18, 25):
            sp = row_span(im, y)
            if not sp:
                continue
            a, b = sp
            w = b - a
            for x in range(a + max(1, w // 6), b - max(1, w // 6) + 1):
                if opaque(im, x, y):
                    put(im, x, y, ap_hi if y < 21 else ap_lo)''','''    elif e == "apron":
        ap_hi = (198, 190, 166)
        ap_lo = (158, 148, 122)
        ap_ed = (112, 104, 84)
        for y in range(18, 25):
            sp = row_span(im, y)
            if not sp:
                continue
            a, b = sp
            inset = 1 if y < 21 else 0
            for x in range(a + inset + 1, b - inset):
                if not opaque(im, x, y):
                    continue
                put(im, x, y, ap_lo if y == 24 else ap_hi)
            if y >= 21:      # 两侧暗边，让围裙有厚度
                for x in (a + 1, b - 1):
                    if opaque(im, x, y):
                        put(im, x, y, ap_ed)''')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched")
