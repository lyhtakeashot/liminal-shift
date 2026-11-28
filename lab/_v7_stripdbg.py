# -*- coding: utf-8 -*-
"""定位 _strip_dress.py 的 FORMAT_GUESS_FAIL：把第一处不一致的原文打出来。"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import _dress_v4_verify as V4  # noqa: E402

text = V4._load_text()
NL = '\r\n' if '\r\n' in text[:4000] else '\n'
root, end = V4.jparse(text, 0)
farr = root['items']['frames']
for fnode in farr['items']:
    snode = fnode['items']['shapes']
    elems = snode['items']
    orig = text[snode['start'] + 1:snode['end'] - 1]
    sep = ',' + NL + V4._IND
    rebuilt = NL + V4._IND + sep.join(text[e['start']:e['end']] for e in elems) + NL + '      '
    fid = fnode['items']['id']['v']
    if rebuilt == orig:
        print(fid, 'OK elems=%d' % len(elems))
        continue
    i = 0
    while i < min(len(orig), len(rebuilt)) and orig[i] == rebuilt[i]:
        i += 1
    print(fid, 'DIFF at array-offset', i, 'elems', len(elems),
          'orig', len(orig), 'rebuilt', len(rebuilt))
    print('  ORIG   ', repr(orig[max(0, i - 120):i + 160]))
    print('  REBUILT', repr(rebuilt[max(0, i - 120):i + 160]))
    break