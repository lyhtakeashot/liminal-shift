# -*- coding: utf-8 -*-
"""v6 任务1：整张地图内容右移 10 格（ΔX=+320），世界仍 4800x3600。

文本级手术（绝不用 json.dump 回写）：
  · shapes：除 label 崖/空房 外的所有形状 —— rect[0] / circle.center[0] /
    polygon 每点 x / house.pos[0] 各 +320
  · hotspots[].pos[0]、hearsay[].at[0]、start_pos[0] +320
  · 河：按平移后的岸线在 x=0..4800 重新采样（保持视觉连续，不分两截）
  · 道路：左右贴边的那几条横向长 rect 延到 0 / 裁到 4800；
    a1-a3 的 32x64 路面瓦按平移后的左侧图案在 x=0..288 补齐，右端越界瓦删除
  · data/npc.json：12 条 pos[0] +320

用法：
  python lab/_shift_x.py --dry      # 只打印计划
  python lab/_shift_x.py --apply    # 写盘
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(ROOT, 'data', 'frames.json')
NPCS = os.path.join(ROOT, 'data', 'npc.json')
DX = 320
GW_PX = 4800
DRESS = ('崖', '空房')


# ---------------------------------------------------------------- 文本扫描
def match_bracket(t, i):
    """t[i] == '[' 或 '{'；返回配对闭括号下标（字符串感知）。"""
    assert t[i] in '[{'
    openc, closec = (('[', ']') if t[i] == '[' else ('{', '}'))
    depth = 0
    instr = False
    esc = False
    j = i
    while j < len(t):
        c = t[j]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == openc:
                depth += 1
            elif c == closec:
                depth -= 1
                if depth == 0:
                    return j
        j += 1
    raise ValueError('unbalanced at %d' % i)


def array_objects(t, key):
    """所有 "<key>": [ ... ] 里的一级 object span 列表（每个数组一组）。"""
    groups = []
    for m in re.finditer(r'"%s"\s*:\s*\[' % re.escape(key), t):
        lb = m.end() - 1
        rb = match_bracket(t, lb)
        objs = []
        j = lb + 1
        while j < rb:
            if t[j] == '{':
                e = match_bracket(t, j)
                objs.append((j, e + 1))
                j = e + 1
            else:
                j += 1
        groups.append((lb, rb, objs))
    return groups


NUM = r'(-?\d+)'
RE_RECT = re.compile(r'"rect"\s*:\s*\[\s*' + NUM + r'\s*,\s*' + NUM + r'\s*,\s*' + NUM + r'\s*,\s*' + NUM)
RE_POS = re.compile(r'"pos"\s*:\s*\[\s*' + NUM + r'\s*,\s*' + NUM)
RE_CENTER = re.compile(r'"center"\s*:\s*\[\s*' + NUM + r'\s*,\s*' + NUM)
RE_AT = re.compile(r'"at"\s*:\s*\[\s*' + NUM + r'\s*,\s*' + NUM)
RE_PAIR = re.compile(r'\[\s*' + NUM + r'\s*,\s*' + NUM + r'\s*\]')


def ind_of(t, pos):
    """pos 所在行行首缩进字符串。"""
    ls = t.rfind('\n', 0, pos) + 1
    m = re.match(r'[ ]*', t[ls:])
    return m.group(0)


def render_poly_points(pts, base_indent):
    """按 frames.json 现有风格渲染 points 数组（每个数独占一行）。"""
    pad = base_indent
    lines = ['[']
    for k, (x, y) in enumerate(pts):
        lines.append('%s  [' % pad)
        lines.append('%s    %d,' % (pad, x))
        lines.append('%s    %d' % (pad, y))
        lines.append('%s  ]%s' % (pad, ',' if k < len(pts) - 1 else ''))
    lines.append('%s]' % pad)
    return '\n'.join(lines)


def render_road_tile(rect):
    return ('        {\n'
            '          "type": "rect",\n'
            '          "label": "路",\n'
            '          "road": true,\n'
            '          "rect": [\n'
            '            %d,\n'
            '            %d,\n'
            '            %d,\n'
            '            %d\n'
            '          ]\n'
            '        }' % tuple(rect))


def apply_edits(t, edits):
    edits = sorted(edits, key=lambda e: e[0], reverse=True)
    out = t
    prev = None
    for s, e, txt in edits:
        if prev is not None and e > prev:
            raise SystemExit('OVERLAP edit %r %r' % ((s, e), prev))
        out = out[:s] + txt + out[e:]
        prev = s
    return out


# ---------------------------------------------------------------- 主流程
def shift_shapes(t, edits, report, dry):
    groups = array_objects(t, 'shapes')
    if len(groups) != 5:
        raise SystemExit('shapes 数组数 %d != 5' % len(groups))
    frame_names = re.findall(r'"id"\s*:\s*"(a\d_\d{4})"', t)
    if len(frame_names) != 5:
        raise SystemExit('frame id 数 %d' % len(frame_names))

    for fi, (lb, rb, objs) in enumerate(groups):
        fid = frame_names[fi]
        road_tiles = []
        road_blocks = []
        for (s, e) in objs:
            sd = json.loads(t[s:e])
            lab = str(sd.get('label', ''))
            typ = sd.get('type')
            if lab in DRESS:
                report.append('%s SKIP dress %s' % (fid, lab))
                continue
            if typ == 'house':
                m = RE_POS.search(t, s, e)
                edits.append((m.start(1), m.end(1), str(int(m.group(1)) + DX)))
                report.append('%s house %s x %s->%s' % (fid, sd.get('id'), m.group(1), int(m.group(1)) + DX))
                continue
            if typ == 'rect':
                m = RE_RECT.search(t, s, e)
                x, y, w, h = (int(g) for g in m.groups())
                is_road = bool(sd.get('road')) or '路' in lab
                if is_road and w == 32 and h == 64 and x + DX >= GW_PX:
                    # 右端越界路面瓦：整块删除（不再加 x 编辑）
                    st = t.rfind('\n', 0, s) + 1
                    tail = e
                    if t[tail:tail + 1] == ',':
                        tail += 1
                    if t[tail:tail + 1] == '\n':
                        tail += 1
                    edits.append((st, tail, ''))
                    road_tiles.append([x + DX, y, w, h])
                    road_blocks.append((s, e))
                    continue
                nx, nw = x + DX, w
                if is_road and w >= 1000 and x <= 400:
                    nx, nw = 0, nx + w          # 左端延到 0
                if nx + nw > GW_PX:
                    nw = GW_PX - nx             # 右端裁到 4800（贴右边界的田/路）
                if nx < 0 or nx + nw > GW_PX:
                    raise SystemExit('%s rect 越界 %s' % (fid, [nx, y, nw, h]))
                edits.append((m.start(1), m.end(1), str(nx)))
                if nw != w:
                    edits.append((m.start(3), m.end(3), str(nw)))
                report.append('%s rect %s %s -> %s' % (fid, lab or '-', [x, y, w, h], [nx, y, nw, h]))
                if is_road and w == 32 and h == 64:
                    road_tiles.append([nx, y, nw, h])
                    road_blocks.append((s, e))
                continue
            if typ == 'circle':
                m = RE_CENTER.search(t, s, e)
                edits.append((m.start(1), m.end(1), str(int(m.group(1)) + DX)))
                report.append('%s circle %s %s->%s' % (fid, lab, m.group(1), int(m.group(1)) + DX))
                continue
            if typ == 'polygon':
                pm = re.search(r'"points"\s*:\s*\[', t[s:e])
                pts_open = s + pm.end() - 1
                pts_close = match_bracket(t, pts_open)
                pts = json.loads(t[pts_open:pts_close + 1])
                if lab == '河':
                    old_bank = [p for p in pts if p[1] > 0]
                    # 旧岸线：x=0..4768 step32（y 即岸线高度）
                    bank_y = [p[1] for p in old_bank]
                    new = []
                    for x in range(0, GW_PX + 1, 32):
                        sx = x - DX
                        if sx <= 0:
                            yy = bank_y[0]
                        else:
                            k = sx // 32
                            yy = bank_y[k] if k < len(bank_y) else bank_y[-1]
                        new.append([x, yy])
                    new.append([GW_PX, 0])
                    new.append([0, 0])
                    base = ind_of(t, s + pm.start())
                    txt = render_poly_points(new, base + '  ')
                    edits.append((pts_open, pts_close + 1, txt))
                    report.append('%s 河 岸线重采样 %d 点 -> %d 点（x=0..4800 连续）'
                                  % (fid, len(pts), len(new)))
                else:
                    for pm2 in RE_PAIR.finditer(t, pts_open, pts_close + 1):
                        x = int(pm2.group(1))
                        if x + DX > GW_PX:
                            raise SystemExit('%s polygon %s 越界 x=%d' % (fid, lab, x))
                        edits.append((pm2.start(1), pm2.end(1), str(x + DX)))
                    report.append('%s polygon %s %d 点 x+320' % (fid, lab, len(pts)))
                continue
            raise SystemExit('%s 未知 shape type=%s label=%s' % (fid, typ, lab))

        # 路面瓦：补左端 / 删右端
        if road_tiles:
            keep = [r for r in road_tiles if r[0] < GW_PX]
            drop = [r for r in road_tiles if r[0] >= GW_PX]
            # 左端图案来自平移后 x∈[384,704) 的主路瓦（y 只取 1472/1504 两条主带）
            src = sorted([r for r in keep if r[1] in (1472, 1504) and 384 <= r[0] < 768])
            add = []
            for (x, y, w, h) in src:
                add.append([x - 384, y, w, h])
            add.sort()
            if add:
                first_road = min(road_blocks)
                # 用第一个路面瓦对象的位置插入（缩进 8）
                pos = first_road[0]
                block = ',\n        '.join(render_road_tile(r) for r in add)
                edits.append((pos, pos, block + ',\n        '))
            for (s, e), r in zip(road_blocks, road_tiles):
                if r[0] >= GW_PX:
                    # 已在 rect 分支删过，这里只统计
                    pass
            report.append('%s 路面瓦 %d 一块：保留 %d / 补左 %d / 删右 %d'
                          % (fid, len(road_tiles), len(keep), len(add), len(drop)))


def shift_points(t, edits, report):
    for key, pat, label in (('hotspots', RE_POS, 'hotspot'),
                            ('hearsay', RE_AT, 'hearsay')):
        for (lb, rb, objs) in array_objects(t, key):
            for (s, e) in objs:
                m = pat.search(t, s, e)
                if not m:
                    raise SystemExit('%s 缺坐标 %r' % (label, t[s:e][:80]))
                edits.append((m.start(1), m.end(1), str(int(m.group(1)) + DX)))
                report.append('%s %s %s->%s' % (label, (json.loads(t[s:e]).get('title') or '')[:12],
                                                m.group(1), int(m.group(1)) + DX))


def shift_start(t, edits, report):
    m = re.search(r'"start_pos"\s*:\s*\[\s*(-?\d+)', t)
    edits.append((m.start(1), m.end(1), str(int(m.group(1)) + DX)))
    report.append('start_pos x %s->%s' % (m.group(1), int(m.group(1)) + DX))


def main():
    dry = '--apply' not in sys.argv
    t = open(FRAMES, encoding='utf-8').read()
    edits, report = [], []
    shift_shapes(t, edits, report, dry)
    shift_points(t, edits, report)
    shift_start(t, edits, report)
    out = apply_edits(t, edits)
    # 语法自检
    doc = json.loads(out)
    if doc['world'] != {'width': 4800, 'height': 3600}:
        raise SystemExit('world 尺寸被改动')
    for f in doc['frames']:
        for s in f['shapes']:
            if s.get('type') == 'rect':
                x, y, w, h = s['rect']
                if x < 0 or x + w > 4800 or y < 0 or y + h > 3600:
                    raise SystemExit('%s rect 越界 %s' % (f['id'], s['rect']))
            if s.get('type') == 'house':
                if s['pos'][0] > 4800:
                    raise SystemExit('%s house 越界' % f['id'])
    print('\n'.join(report))
    print('---- edits', len(edits), 'JSON OK, shapes/frame:',
          [len(f['shapes']) for f in doc['frames']])
    if dry:
        print('DRY（未写盘）')
        return
    with open(FRAMES, 'w', encoding='utf-8', newline='') as fh:
        fh.write(out)
    # npc.json
    nt = open(NPCS, encoding='utf-8').read()
    n2, n = re.subn(r'("pos"\s*:\s*\[)(-?\d+)',
                    lambda m: m.group(1) + str(int(m.group(2)) + DX), nt)
    with open(NPCS, 'w', encoding='utf-8', newline='') as fh:
        fh.write(n2)
    nd = json.loads(n2)
    bad = [x for x in nd['npcs'] if not (0 <= x['pos'][0] < 4800)]
    print('npc 平移 %d 条，越界 %d' % (n, len(bad)))
    print('WROTE', FRAMES, NPCS)


if __name__ == '__main__':
    main()