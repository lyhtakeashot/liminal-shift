import re,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_npc_v3.py"
t=open(p,encoding="utf-8").read()
t=t.replace('''OPS = {
    "w1": dict(trousers="wide", head="scarf", extra="apron"),
    "w2": dict(trousers="wide", head="bun", extra="apron"),
    "m1": dict(trousers="split", head="straw", extra="none"),
    "m2": dict(trousers="split", head="cap", extra="none"),
    "w3": dict(trousers="wide", head="scarf", extra="cane"),
    "m3": dict(trousers="split", head="cap", extra="beard"),
}''','''OPS = {
    "w1": dict(trousers="split", head="scarf", extra="none"),
    "w2": dict(trousers="split", head="bun", extra="none"),
    "m1": dict(trousers="split", head="straw", extra="none"),
    "m2": dict(trousers="split", head="cap", extra="none"),
    "w3": dict(trousers="split", head="none", extra="cane"),
    "m3": dict(trousers="split", head="cap", extra="beard"),
}''')
# w1 头巾改成明确的灰蓝粗布，别白成一团
t=t.replace('''        "hair": ((150, 146, 136), (200, 196, 186), (236, 233, 226)),''','''        "hair": ((118, 122, 126), (156, 160, 164), (196, 200, 204)),''')
open(p,"w",encoding="utf-8",newline="\n").write(t)
