import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_greybox_baseline.txt"
s=open(p,encoding="utf-8").read()
s=s.replace("to_a5=8239","to_a5=8241")
s=s.replace("blocked_at_step=[145, 118, 768, 395]","blocked_at_step=[145, 118, 768, 393]")
s=s.replace("# 都变成可站，原先在第 5 帧被 a5 的墙挡住），blocked_at_step 末项 397 → 395（-2，同上）。",
            "# 都变成可站，原先在第 5 帧被 a5 的墙挡住），blocked_at_step 末项 397 → 395（-2，同上）。\n# 2026-11-30「四合院房间补门」那次：to_a5 8239 → 8241（再 +2），blocked_at_step 末项 395 → 393（-2）。")
open(p,"w",encoding="utf-8",newline="").write(s)
print("ok")
