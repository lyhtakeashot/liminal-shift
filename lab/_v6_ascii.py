# -*- coding: utf-8 -*-
"""map v6 a4 ASCII before/after (格). Output UTF-8 lab/_v6_ascii_out.txt."""
T = 32
out = []
def P(s=""):
    out.append(s)

# grid: x 100..140 (step 2), y 44..90 (step 2); each row one y line
X0, X1, XS = 100, 140, 2
Y0, Y1, YS = 44, 92, 2

def render(zheng_y):
    lines = []
    for y in range(Y1, Y0 - 1, -YS):
        row = []
        for x in range(X0, X1 + 1, XS):
            ch = " "
            # main road band y 50..54, x >= 73.5
            if 50 <= y <= 54 and x >= 73.5:
                ch = "="
            # field x112.5..140 y10..22 (not in range mostly)
            if 10 <= y <= 22 and 112.5 <= x <= 140:
                ch = "F"
            # zheng lot 19x12
            if 108 <= x <= 127 and zheng_y <= y <= zheng_y + 12:
                ch = "#"
            # road sign at x=106.3, y=54.125..55.125
            if 54.125 <= y <= 55.125 and 106 <= x <= 107:
                ch = "!"
            row.append(ch)
        lines.append("%3d |%s|" % (y, "".join(row)))
    return lines

P("     x 100..140 格 (每字符 2 格)  y 44..92 格 (每行 2 格)")
P("     '=' 主路带(y50..54)  '#' 郑家 lot(19x12)  '!' 路标(x106.3)")
P("=== 改前 zheng_a4 pos=(108,72) 格 ===")
P("      " + "".join(str((x//10)%10) for x in range(X0, X1+1, XS)))
P("      " + "".join(str(x%10) for x in range(X0, X1+1, XS)))
for l in render(72): P(l)
P("=== 改后 zheng_a4 pos=(108,58) 格 ===")
P("      " + "".join(str((x//10)%10) for x in range(X0, X1+1, XS)))
P("      " + "".join(str(x%10) for x in range(X0, X1+1, XS)))
for l in render(58): P(l)

open("lab/_v6_ascii_out.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("OK")
