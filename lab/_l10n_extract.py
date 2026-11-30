# -*- coding: utf-8 -*-
"""Dump every CJK string literal in the given GDScript files (line number + raw)."""
import re, sys

CJK = re.compile(r'[\u4e00-\u9fff]')
STR = re.compile(r'"((?:[^"\\]|\\.)*)"')

lines_out = []
total = 0
for fn in sys.argv[1:]:
    src = open(fn, encoding='utf-8').read()
    found = []
    for m in STR.finditer(src):
        s = m.group(1)
        if CJK.search(s):
            found.append((src[:m.start()].count('\n') + 1, s))
    total += len(found)
    lines_out.append('### %s  (%d)' % (fn, len(found)))
    for ln, s in found:
        lines_out.append('  %4d  %s' % (ln, s))
lines_out.append('TOTAL %d' % total)
open('lab/_l10n_ending_dump.txt', 'w', encoding='utf-8', newline='\n').write('\n'.join(lines_out))
print('wrote', total)