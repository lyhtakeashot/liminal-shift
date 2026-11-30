import sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/diary_view.gd"
s=open(p,encoding="utf-8").read()
blk='''## 当前翻开的书是哪一本（`book()` 的 id）。collect_copy 用它决定入档哪张卡。
var _book_key := "mill"


'''
s=s.replace(blk,"",1)
# 放到 var open / var _single 附近
import re
for anchor in ('var open := false','var _single := false'):
    if anchor in s:
        s=s.replace(anchor, blk+anchor,1); print("moved before",anchor); break
else:
    print("anchor MISS")
open(p,"w",encoding="utf-8",newline="\n").write(s)
