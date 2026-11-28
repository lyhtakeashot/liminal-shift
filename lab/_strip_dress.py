# -*- coding: utf-8 -*-
"""临时把 data/frames.json 里的 dress 形状（label 崖/坡肩/围栏/空房 或 note 以 v4 开头）
用**文本级 span 删除**拿掉，好让 lab/_dump_solids.gd 导出的 solid_rects 不含山体自己。

  python lab/_strip_dress.py --strip     # 写回「不含 dress」的 frames.json
  python lab/_strip_dress.py --restore    # 从 lab/_frames_v4_backup.json 原样还原（字节级）

绝对不 json.dump 回写：这个文件被 json 回写毁过格式。
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _dress_v4_verify as V4

ROOT = V4.ROOT
FRAMES = V4.FRAMES_PATH
BACKUP = os.path.join(ROOT, 'lab', '_frames_v4_backup.json')


def strip():
    text = V4._load_text()
    n0 = len(text)
    NL = '\r\n' if '\r\n' in text[:4000] else '\n'
    root, end = V4.jparse(text, 0)
    assert end <= len(text)
    farr = root['items']['frames']
    edits = []
    total_keep = total_drop = 0
    for fnode in farr['items']:
        snode = fnode['items']['shapes']
        elems = snode['items']
        orig = text[snode['start'] + 1:snode['end'] - 1]
        sep = ',' + NL + V4._IND
        rebuilt = NL + V4._IND + sep.join(text[e['start']:e['end']] for e in elems) + NL + '      '
        if rebuilt != orig:
            raise SystemExit('FORMAT_GUESS_FAIL at %d' % snode['start'])
        keep = []
        drop = 0
        for e in elems:
            sd = V4._sd_of(text, e)
            lab = str(sd.get('label', ''))
            if lab in V4.DROP_LABELS or V4.is_v4(sd):
                drop += 1
                continue
            keep.append(text[e['start']:e['end']])
        total_keep += len(keep)
        total_drop += drop
        inner = NL + V4._IND + sep.join(keep) + NL + '      '
        edits.append((snode['start'] + 1, snode['end'] - 1, inner))
        print('  frame %-9s keep=%d drop=%d'
              % (fnode['items']['id']['v'], len(keep), drop))
    for st, en, rep in sorted(edits, key=lambda t: -t[0]):
        text = text[:st] + rep + text[en:]
    with open(FRAMES, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)
    print('STRIPPED %d bytes -> %d bytes  keep=%d drop=%d'
          % (n0, len(text), total_keep, total_drop))


def restore():
    shutil.copyfile(BACKUP, FRAMES)
    print('RESTORED from %s (%d bytes)' % (BACKUP, os.path.getsize(FRAMES)))


if __name__ == '__main__':
    if '--restore' in sys.argv:
        restore()
    else:
        strip()