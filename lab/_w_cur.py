# -*- coding: utf-8 -*-
import io, json
keys = [
 "甲：民国十五年那场大水，你还记得？",
 "乙：可不就是。水嘛，说来就来。",
 "乙：动锄头了？判了几年？",
 "甲：提什么提。地里的活还没干完。",
 "乙：什么东西？",
 "甲：老辈子的事，谁还记得。",
 "乙：判了三年，当场就判了。人证物证都在。",
 "甲：邪门。",
 "乙：邪门。",
 "乙：那就别挖了呗。",
 "甲：仁至义尽。陆家也认了。",
 "乙：也是。",
]
src = io.open("scripts/l10n_en.gd", encoding="utf-8").read()
out = io.open("lab/_l10n_voicefix_cur.txt", "w", encoding="utf-8", newline="\n")
for k in keys:
    lit = json.dumps(k, ensure_ascii=False)
    i = src.find(lit)
    if i < 0:
        out.write("MISSING KEY %s\n" % k)
        continue
    j = src.find("\n", i)
    out.write("%s\n    -> %s\n" % (k, src[i:j]))
out.close()
print(io.open("lab/_l10n_voicefix_cur.txt", encoding="utf-8").read())
