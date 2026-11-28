# -*- coding: utf-8 -*-
"""比对 HEAD 与工作区的烘焙场景，忽略节点名/unique_id，只看「节点类型 + 纹理 + 几何」的多重集合。

目的：证明这次重烘除了「东街 8 面院墙 + 3 扇门 进来、3 栋空房 出去」之外，
没有把别人工作区里未提交的崖面改动烘进去。
"""
import collections
import subprocess
import sys

FRAMES = ['a1_1926', 'a2_1951', 'a3_1976', 'a4_2001', 'a5_2026']


def load(text):
    nodes = []
    cur = None
    for ln in text.split('\n'):
        s = ln.strip()
        if s.startswith('[node name='):
            if cur:
                nodes.append(cur)
            cur = {'type': 'node', 'props': collections.Counter()}
        elif s.startswith('[ext_resource'):
            continue
        elif cur is not None and '=' in s and not s.startswith('['):
            k, v = s.split('=', 1)
            k = k.strip()
            v = v.strip()
            if k in ('texture', 'polygon', 'uv', 'position', 'modulate', 'polygons',
                     'texture_repeat', 'scale'):
                cur['props'][(k, v)] += 1
        elif s.startswith('[') and cur is not None:
            nodes.append(cur)
            cur = None
    if cur:
        nodes.append(cur)
    return [tuple(sorted(n['props'].items())) for n in nodes]


def main():
    bad = 0
    for fid in FRAMES:
        p = 'scenes/world/world_%s.tscn' % fid
        head = subprocess.run(['git', 'show', 'HEAD:%s' % p], capture_output=True).stdout.decode('utf-8')
        now = open(p, encoding='utf-8').read()
        a, b = collections.Counter(load(head)), collections.Counter(load(now))
        minus = a - b
        plus = b - a
        print('=' * 72)
        print('%s  节点 %d -> %d   仅删 %d   仅增 %d' % (fid, sum(a.values()), sum(b.values()),
                                                     sum(minus.values()), sum(plus.values())))
        for k in minus:
            print('  - %s' % describe(k))
        for k in plus:
            print('  + %s' % describe(k))
        if minus or plus:
            # 只允许东街那几件东西
            allowed = ('wall_courtyard', 'empty_e')
            leak = [describe(k) for k in list(minus) + list(plus)
                    if not any(t in describe(k) for t in allowed)]
            if leak:
                bad += 1
                print('  !! 意料之外的差异 %d 项' % len(leak))
            else:
                print('  OK 差异全部是院墙/院门/空房')
    print('=' * 72)
    print('BAKE_DIFF_BAD=%d' % bad)
    return 0 if bad == 0 else 1


def describe(key):
    d = dict(key)
    tex = d.get('texture', '')
    if tex.startswith('SubResource'):
        tex = tex
    pts = d.get('polygon', '')
    n = pts.count('(') if pts else 0
    pos = d.get('position', '')
    return '%s pts=%d pos=%s' % (tex or d.get('modulate', '?'), n, pos or '-')


sys.exit(main())