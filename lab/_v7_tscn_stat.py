# -*- coding: utf-8 -*-
"""按节点类型 / 纹理路径统计 HEAD 与工作区的烘焙场景（解析 SubResource -> ext_resource）。

用法：python lab/_v7_tscn_stat.py [帧id...]
"""
import collections
import re
import subprocess
import sys

FRAMES = sys.argv[1:] or ['a1_1926', 'a2_1951', 'a3_1976', 'a4_2001', 'a5_2026']


def parse(text):
    ext = {}
    for m in re.finditer(r'^\[ext_resource type="[^"]+" path="([^"]+)" id="([^"]+)"\]', text, re.M):
        ext[m.group(2)] = m.group(1)
    sub = {}
    for m in re.finditer(r'^\[sub_resource[^\]]*\bid="([^"]+)"\]\n(.*?)(?=\n\[)', text, re.M | re.S):
        sid, body = m.group(1), m.group(2)
        t = re.search(r'^texture = ExtResource\("([^"]+)"\)', body, re.M)
        if t:
            sub[sid] = ext.get(t.group(1), t.group(1))
    nodes = []
    for m in re.finditer(r'^\[node name="([^"]+)" type="([^"]+)"[^\]]*\]\n(.*?)(?=\n\[|\Z)', text, re.M | re.S):
        name, typ, body = m.group(1), m.group(2), m.group(3)
        tex = ''
        t = re.search(r'^texture = (SubResource|ExtResource)\("([^"]+)"\)', body, re.M)
        if t:
            tex = sub.get(t.group(2), ext.get(t.group(2), t.group(2))) if t.group(1) == 'SubResource' \
                else ext.get(t.group(2), t.group(2))
        tex = tex.split('/')[-1]
        pts = re.search(r'^polygon = PackedVector2Array\((.*?)\)$', body, re.M | re.S)
        nodes.append((typ, tex, len(pts.group(1).split(',')) if pts and pts.group(1).strip() else 0))
    return collections.Counter(nodes)


def main():
    ok = True
    for fid in FRAMES:
        p = 'scenes/world/world_%s.tscn' % fid
        head = subprocess.run(['git', 'show', 'HEAD:' + p], capture_output=True).stdout.decode('utf-8')
        now = open(p, encoding='utf-8').read()
        a, b = parse(head), parse(now)
        minus, plus = a - b, b - a
        print('=' * 76)
        print('%s  nodes %d -> %d' % (fid, sum(a.values()), sum(b.values())))
        for k in sorted(minus, key=lambda k: -minus[k]):
            print('  - %-12s %-28s pts=%-3d x%d' % (k[0], k[1], k[2], minus[k]))
        for k in sorted(plus, key=lambda k: -plus[k]):
            print('  + %-12s %-28s pts=%-3d x%d' % (k[0], k[1], k[2], plus[k]))
        for (typ, tex, pts), n in minus.items():
            if tex and 'wall_courtyard' not in tex:
                ok = False
        for (typ, tex, pts), n in plus.items():
            if 'wall_courtyard' not in tex:
                ok = False
    print('=' * 76)
    print('TSCN_DIFF_OK=%s（true = 差异只有院墙/院门）' % str(ok).lower())


main()