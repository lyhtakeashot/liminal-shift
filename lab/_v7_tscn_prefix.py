# -*- coding: utf-8 -*-
"""对比 HEAD 与工作区烘焙场景的「节点名前缀」计数，确认少的那些节点就是 empty_e* 的墙。"""
import collections
import re
import subprocess
import sys

FRAMES = sys.argv[1:] or ['a1_1926', 'a5_2026']


def prefixes(text):
    names = re.findall(r'^\[node name="([^"]+)"', text, re.M)
    c = collections.Counter()
    for n in names:
        c[re.split(r'[_0-9]', n)[0] or n] += 1
    return c


for fid in FRAMES:
    p = 'scenes/world/world_%s.tscn' % fid
    head = subprocess.run(['git', 'show', 'HEAD:' + p], capture_output=True).stdout.decode('utf-8')
    now = open(p, encoding='utf-8').read()
    a, b = prefixes(head), prefixes(now)
    print('=' * 70)
    print('%s  nodes %d -> %d' % (fid, sum(a.values()), sum(b.values())))
    for k in sorted(set(a) | set(b)):
        if a[k] != b[k]:
            print('  %-12s %4d -> %4d' % (k, a[k], b[k]))