import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_greybox_baseline.txt"
s=open(p,encoding="utf-8").read()
note = """# 2026-11-30「四合院内部房间一个都无法探索」那次（只改 _ref/houses/houses_data.json）：
# shen_a5 的 doors 从 1 扇（26,24）扩到 9 扇（补 10,12 / 15,10 / 21,10 / 26,12 / 10,17 / 10,21 / 10,25 / 14,26），
# 每个房间都开向连廊或天井 ⇒ a5 墙层实心格 1204 → 1196（-8，正好 8 个新门洞格）；
# 三个候选门位 (10,16)/(10,20)/(10,24) 因门内紧贴「衣橱/碗橱/柜」通不过，改成 (10,17)/(10,21)/(10,25)。
"""
s = s.replace("solids=[626, 687, 721, 1021, 1204]", note + "solids=[626, 687, 721, 1021, 1196]")
s = s.replace("a7719cc25e94]", "a7719cc25e94]").replace("21a7dcfa9bca]", "5843299e8b16]")
open(p,"w",encoding="utf-8",newline="").write(s)
print(s.splitlines()[-2:])
