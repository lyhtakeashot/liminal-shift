import sys,re,json
sys.stdout.reconfigure(encoding="utf-8")
src=open("scripts/l10n_en.gd",encoding="utf-8").read()
keys={json.loads('"%s"'%k) for k,_ in re.findall(r'"((?:[^"\\]|\\.)*)"\s*:\s*"((?:[^"\\]|\\.)*)"\s*,', src)}
for n in ["祖宗牌位","灶台","八仙桌","彩电柜","储物柜","牌位","双人床","酒坛","货架","书桌"]:
    print(f"{n}: {'EXISTS' if n in keys else 'missing'}")
