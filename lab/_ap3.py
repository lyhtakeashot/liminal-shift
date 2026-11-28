import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_npc_grid.py"
t=open(p,encoding="utf-8-sig").read()
t=t.replace("""            if col is None:
                col = src_colors[ch]""",
"""            if ch in "wxy" and col is None:
                col = pal["body"].get("k")   # 主角身上的金饰按衣料处理，别留黄拉链
            if col is None:
                col = src_colors[ch]""")
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("gold->cloth")
