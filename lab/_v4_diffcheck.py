#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HEAD 版 vs 当前版 data/frames.json 的逐项对账（只读）。"""
from __future__ import print_function

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TILE = 32


def load(p):
    return json.load(open(p, encoding='utf-8'))


def main():
    head_raw = subprocess.check_output(['git', 'show', 'HEAD:data/frames.json'], cwd=ROOT)
    head = json.loads(head_raw.decode('utf-8'))
    cur = load(os.path.join(ROOT, 'data', 'frames.json'))

    print('顶层：world/safe_top/safe_bottom/start_frame/start_pos 相同 = %s'
          % all(head[k] == cur[k] for k in
                ('world', 'safe_top', 'safe_bottom', 'start_frame', 'start_pos')))
    print('帧序：%s -> %s' % ([f['id'] for f in head['frames']], [f['id'] for f in cur['frames']]))
    for fo, fc in zip(head['frames'], cur['frames']):
        fid = fo['id']
        hs_o = {s.get('label') for s in fo['shapes']}
        nonroad_o = [s for s in fo['shapes'] if s.get('label') != '路']
        nonroad_c = [s for s in fc['shapes'] if s.get('label') != '路']
        print('--- %s ---' % fid)
        print('  hotspots 相同 = %s（%d 条）' % (fo['hotspots'] == fc['hotspots'],
                                              len(fc['hotspots'])))
        print('  year/ground/_note 相同 = %s' %
              all(fo.get(k) == fc.get(k) for k in ('year', 'ground', '_note')))
        # 非路 shapes：a1-a3 应完全一致；a4/a5 只少「山」
        if nonroad_o == nonroad_c:
            print('  非路 shapes 完全相同（%d 个）' % len(nonroad_c))
        else:
            gone = [s for s in nonroad_o if s not in nonroad_c]
            new = [s for s in nonroad_c if s not in nonroad_o]
            print('  非路 shapes 差异：少 %d 个 %s / 多 %d 个 %s'
                  % (len(gone), [s.get('label') for s in gone],
                     len(new), [s.get('label') for s in new]))
            # 逐 id 比对 house
            for s in gone:
                if s.get('type') == 'house':
                    nc = [t for t in nonroad_c if t.get('id') == s['id']]
                    print('    house %s: %s -> %s'
                          % (s['id'], s.get('pos'), nc[0].get('pos') if nc else 'GONE'))
            for s in nonroad_o:
                if s.get('type') == 'house':
                    nc = [t for t in nonroad_c if t.get('id') == s['id']]
                    if nc and (nc[0].get('pos') != s.get('pos')
                               or nc[0].get('solid') != s.get('solid')):
                        print('    house %s: pos %s -> %s, solid %s -> %s'
                              % (s['id'], s.get('pos'), nc[0].get('pos'),
                                 s.get('solid'), nc[0].get('solid')))
        ro = [s['rect'] for s in fo['shapes']
              if s.get('label') == '路' and s.get('type') == 'rect']
        rc = [s['rect'] for s in fc['shapes']
              if s.get('label') == '路' and s.get('type') == 'rect']
        if ro != rc:
            print('  路块 %d -> %d 个；尺寸集合 %s -> %s'
                  % (len(ro), len(rc),
                     sorted({(r[2], r[3]) for r in ro}), sorted({(r[2], r[3]) for r in rc})))
            ys = sorted({r[1] // TILE for r in rc})
            print('  新路块行集合（格）%s；y 全部 %d 对齐 = %s'
                  % (ys, TILE, all(r[1] % TILE == 0 and r[0] % TILE == 0 for r in rc)))
    return 0


if __name__ == '__main__':
    sys.exit(main())