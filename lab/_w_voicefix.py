# -*- coding: utf-8 -*-
import io
p = "scripts/l10n_en.gd"
s = io.open(p, encoding="utf-8").read()

pairs = [
 ("甲：民国十五年那场大水，你还记得？",
  "A: You remember the great flood, the fifteenth year of the Republic?"),
 ("乙：可不就是。水嘛，说来就来。",
  "B: That's how. Water doesn't knock. It just comes."),
 ("乙：动锄头了？判了几年？",
  "B: Hoes? Did they do time for it?"),
 ("甲：提什么提。地里的活还没干完。",
  "A: Said what about them. The field isn't finished."),
 ("乙：什么东西？",
  "B: What kind of something?"),
 ("甲：老辈子的事，谁还记得。",
  "A: Who still remembers those days?"),
 ("乙：判了三年，当场就判了。人证物证都在。",
  "B: Three years, sentenced on the spot. Witnesses and all the evidence."),
 ("甲：邪门。",
  "A: Cursed."),
 ("乙：邪门。",
  "B: Bad luck."),
 ("乙：那就别挖了呗。",
  "B: Then just don't dig."),
 ("甲：仁至义尽。陆家也认了。",
  "A: They did right by them. The Lus accepted."),
 ("乙：也是。",
  "B: Yeah, fair enough."),
]

old = {
 "甲：民国十五年那场大水，你还记得？": "A: You remember the great flood, the fifteenth year?",
 "乙：可不就是。水嘛，说来就来。": "B: That's how. Water doesn't knock.",
 "乙：动锄头了？判了几年？": "B: Hoes? Did they get time for it?",
 "甲：提什么提。地里的活还没干完。": "A: Said what. The field isn't finished.",
 "乙：什么东西？": "B: Something what?",
 "甲：老辈子的事，谁还记得。": "A: Who still remembers the old days.",
 "乙：判了三年，当场就判了。人证物证都在。": "B: Three years, sentenced on the spot. Witnesses and all.",
 "甲：邪门。": "A: Uncanny.",
 "乙：邪门。": "B: Uncanny.",
 "乙：那就别挖了呗。": "B: Then don't dig at all.",
 "甲：仁至义尽。陆家也认了。": "A: They did right by them. The Lus took it.",
 "乙：也是。": "B: Fair enough.",
}
n = 0
for k, vnew in pairs:
    a = '"%s": "%s",' % (k, old[k])
    b = '"%s": "%s",' % (k, vnew)
    assert s.count(a) == 1, "anchor miss: " + k
    s = s.replace(a, b)
    n += 1
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("replaced %d entries" % n)
