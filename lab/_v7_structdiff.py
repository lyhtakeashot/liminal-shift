# -*- coding: utf-8 -*-
"""v7 结构级 frames.json diff：逐帧比 HEAD 与工作区，只报告差异项。

用法：python lab/_v7_structdiff.py
输出：每帧 删了哪些 shape / 加了哪些 shape / 热点前后对照，最后给总数。
"""
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')


def load_head():
    raw = subprocess.run(['git', 'show', 'HEAD:data/frames.json'],
                         capture_output=True, check=True).stdout
    return json.loads(raw.decode('utf-8'))


def sig(s):
    """shape 的稳定指纹（用于多重集合比较）。"""
    return json.dumps(s, sort_keys=True, ensure_ascii=False)


def short(s):
    if s.get('type') == 'house':
        return 'house:%s@%s' % (s.get('id'), s.get('pos'))
    if s.get('type') == 'rect':
        return 'rect:%s@%s' % (s.get('label') or '(none)', s.get('rect'))
    if s.get('type') == 'polygon':
        return 'polygon:%s(points=%d)' % (s.get('label') or '(none)',
                                         len(s.get('points') or []))
    if s.get('type') == 'circle':
        return 'circle:%s@%s' % (s.get('label') or '(none)', s.get('pos'))
    return '%s:%s' % (s.get('type'), s.get('label'))


def main():
    head = load_head()
    new = json.load(open('data/frames.json', encoding='utf-8'))
    assert [f['id'] for f in head['frames']] == [f['id'] for f in new['frames']]
    for fh, fn in zip(head['frames'], new['frames']):
        sh = [sig(s) for s in fh['shapes']]
        sn = [sig(s) for s in fn['shapes']]
        gone = list(sh)
        for s in sn:
            if s in gone:
                gone.remove(s)
        added = list(sn)
        for s in sh:
            if s in added:
                added.remove(s)
        print('=' * 72)
        print(fh['id'], 'shapes %d -> %d' % (len(sh), len(sn)),
              ' 删 %d  加 %d' % (len(gone), len(added)))
        # 删的按出现顺序（指纹转回短描述要原始对象）
        for s in fh['shapes']:
            if sig(s) in gone:
                print('  - ' + short(s))
                gone.remove(sig(s))
        for s in fn['shapes']:
            if sig(s) in added:
                print('  + ' + short(s))
                added.remove(sig(s))
        # 热点
        hs = {tuple(h['pos']): h for h in fh['hotspots']}
        hn = {tuple(h['pos']): h for h in fn['hotspots']}
        for k in hs:
            if k not in hn:
                print('  H- %s %s' % (k, hs[k]['title']))
        for k in hn:
            if k not in hs:
                print('  H+ %s %s' % (k, hn[k]['title']))
        # 键集合
        if set(fh) != set(fn):
            print('  !! frame keys', set(fh), '->', set(fn))
        for k in ('npcs', 'hearsay'):
            if json.dumps(fh.get(k), sort_keys=True) != json.dumps(fn.get(k), sort_keys=True):
                print('  !! %s 变了' % k)


main()