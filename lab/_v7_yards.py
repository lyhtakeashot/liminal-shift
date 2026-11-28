# -*- coding: utf-8 -*-
"""v7 东街院子：把三间连排空房（empty_e1/e2/e3）换成三个独立院子。

**文本级定点改写**（绝不 json.dump —— 那份文件里 points/at 是手写紧凑数组，
重排会制造几千行假 diff）。脚本幂等：跑第二遍不再变形。

布局（五帧完全相同，实测 y40..45 / x106..136 是五帧同时空闲的唯一直条）：
  院1 x106..114 / 院2 x117..125 / 院3 x128..136，各 9 格宽；
  北墙 y40 一整条 x106..136（31 格，跨过三条缝 ⇒ 缝是死巷、不是穿行道）；
  每院东西墙 y41..44；南墙 y45 整 9 格；南墙正中偏右 2 格是"院门"（钉死）。
  ⇒ 内腔 7 格宽 × 4 格高，五帧都不可达。

为什么内腔里没有房子：见 docs/FEEDBACK-east-yard-v7.md「§2 表为什么放不下」。
最小房族 zhou 的 lot 是 11×6，内腔只有 7×4；把院子撑到能放 zhou 需要 13 格宽
⇒ 3 院 + 2 缝 = 43 格 > 这条带可用 31 格（西边被 a3 的斜路咬掉，东边是崖）。

用法: python lab/_v7_yards.py [--dry]
"""
import io
import json
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
TILE = 32
P = 'data/frames.json'
DRY = '--dry' in sys.argv

YARD_X = [106, 117, 128]
YARD_W = 9
GATE_OFF = 4          # 院门落在 X+4..X+5
Y_TOP, Y_BOT = 40, 45  # 北墙 y40、南墙 y45

# ---- 三个热点的正文（原来写的是「从窗缝看见空屋」，空院没有窗，必须重写）----
HOT = [
    ('院门 · 东街 · 钉死（一）',
     '两扇木板门从外钉死，钉子锈成一片，缝里塞着陈年的泥。门框歪了，'
     '墙头的土簌簌往下掉。门缝底下透不出光。'),
    ('院门 · 东街 · 钉死（二）',
     '门上横着两道铁条，钉头被砸扁，木板上还留着当年拆门框的撬痕。'
     '这扇门从钉上那天起就没打算再开。'),
    ('院门 · 东街 · 钉死（三）',
     '门板钉得比别家厚，木条从门框一直压到门槛。最后钉上去那颗钉还露着半截，'
     '锈水在木头上淌了一道。'),
]
HOT_POS = [(YARD_X[i] + GATE_OFF, 47) for i in range(3)]   # 门前的街上（gy47 五帧都可站）


def obj_span(text, anchor_idx):
    """anchor_idx 落在某个 8 空格缩进的 JSON object 里 ⇒ 返回 (start, end)（end 不含逗号）。"""
    start = text.rfind('\n        {', 0, anchor_idx) + 1
    assert start > 0, anchor_idx
    end = text.find('\n        }', anchor_idx)
    assert end > 0, anchor_idx
    return start, end + len('\n        }')


def remove_object(text, start, end):
    """删掉 [start,end) 这个对象，顺带把逗号修正成合法 JSON。"""
    if text[end:end + 1] == ',':
        return text[:start] + text[end + 1:]
    # 最后一个元素：没有尾逗号 ⇒ 需要吃掉前一个元素后面的逗号
    j = len(text[:start].rstrip()) - 1
    tail = text[j:start]
    assert tail.strip() in (',', ''), repr(tail[-40:])
    if tail.strip() == ',':
        return text[:j] + text[start:]
    return text[:start] + text[end:]


def strip_label(text, label):
    """删掉所有 label==label 的 rect 对象（幂等用）。"""
    n = 0
    while True:
        i = text.find('"label": "%s"' % label)
        if i < 0:
            return text, n
        s, e = obj_span(text, i)
        text = remove_object(text, s, e)
        n += 1


def strip_house(text, hid):
    n = 0
    while True:
        i = text.find('"id": "%s"' % hid)
        if i < 0:
            return text, n
        s, e = obj_span(text, i)
        text = remove_object(text, s, e)
        n += 1


def rect_obj(cells, label, color=None):
    x, y, w, h = cells
    px = [x * TILE, y * TILE, w * TILE, h * TILE]
    body = ('        {\n'
            '          "type": "rect",\n'
            '          "label": "%s",\n'
            '          "solid": true,\n' % label)
    if color:
        body += '          "color": "%s",\n' % color
    body += ('          "rect": [\n'
             '            %d,\n'
             '            %d,\n'
             '            %d,\n'
             '            %d\n'
             '          ]\n'
             '        }' % tuple(px))
    return body


def yard_objects():
    """北墙一整条 + 每院 东/西 两面 + 一条**贯通的**南墙 + 南墙上的三个院门。

    南墙为什么必须贯通（v7 教训）：三院各自 9 格宽的南墙会在院与院之间留出
    2 格进深 4 格宽的敞口，"草地缝"就从街面一路通到北墙，EASTROW 的
    「连排内部不可达」直接红（reached=12）。整条封死之后，缝变成被院墙
    夹住的死空格（从顶视图看得见草，人进不去）——正是 §2 说的「院墙把缝堵住」。
    """
    out = [rect_obj((YARD_X[0], Y_TOP, YARD_X[-1] + YARD_W - YARD_X[0], 1), '院墙')]
    for X in YARD_X:
        out.append(rect_obj((X, Y_TOP + 1, 1, Y_BOT - Y_TOP - 1), '院墙'))       # 西墙
        out.append(rect_obj((X + YARD_W - 1, Y_TOP + 1, 1, Y_BOT - Y_TOP - 1), '院墙'))  # 东墙
    out.append(rect_obj((YARD_X[0], Y_BOT, YARD_X[-1] + YARD_W - YARD_X[0], 1), '院墙'))
    for X in YARD_X:
        # 院门：单独一块 2 格，绘制顺序在南墙之后 ⇒ 盖在南墙上
        out.append(rect_obj((X + GATE_OFF, Y_BOT, 2, 1), '院门', '#6a4a30'))
    return out


def find_shapes_end(text, lo, hi):
    """返回该帧 shapes 数组 `]` 之前的位置（即插入点）。"""
    m = re.compile(r'\n      "shapes": \[').search(text, lo, hi)
    assert m, 'shapes 锚点没找到'
    end = text.find('\n      ]', m.end())
    assert 0 < end < hi, 'shapes 收口没找到'
    return end


def frame_windows(text):
    ids = re.findall(r'"id": "(a[1-5]_\d{4})"', text)
    assert len(ids) == 5, ids
    pos = [text.find('"id": "%s"' % i) for i in ids]
    wins = []
    for k, i in enumerate(ids):
        lo = pos[k]
        hi = pos[k + 1] if k + 1 < len(pos) else len(text)
        wins.append((i, lo, hi))
    return wins


def replace_hotspot(text, ox, oy, nx, ny, title, body):
    m = re.compile(r'"pos": \[\s*%d,\s*%d\s*\]' % (ox, oy)).search(text)
    assert m, '热点 %d,%d 没找到' % (ox, oy)
    s, e = obj_span(text, m.start())
    comma = ',' if text[e:e + 1] == ',' else ''
    new = ('        {\n'
           '          "pos": [\n'
           '            %d,\n'
           '            %d\n'
           '          ],\n'
           '          "title": %s,\n'
           '          "reach": 72,\n'
           '          "text": %s\n'
           '        }%s') % (nx, ny, json.dumps(title, ensure_ascii=False),
                          json.dumps(body, ensure_ascii=False), comma)
    return text[:s] + new + text[e + len(comma):]


def main():
    raw = io.open(P, encoding='utf-8').read()
    before = json.loads(raw)
    text = raw

    # 1) 幂等清理
    for lab in ('院墙', '院门'):
        text, n = strip_label(text, lab)
        if n:
            print('清理旧 %s 对象 %d 个' % (lab, n))
    for hid in ('empty_e1', 'empty_e2', 'empty_e3'):
        text, n = strip_house(text, hid)
        assert n == 5, (hid, n)   # 五帧各一条

    # 2) 逐帧插院子
    for fid, lo, hi in frame_windows(text):
        # 窗口在删除后会变，重新算
        m = re.compile(r'"id": "%s"' % fid).search(text)
        lo = m.start()
        end = find_shapes_end(text, lo, len(text))
        objs = ',\n'.join(yard_objects())
        # 数组末元素没有尾逗号 ⇒ 断言它是个对象收口
        prev = text[:end].rstrip()
        assert prev.endswith('}'), prev[-60:]
        text = text[:end] + ',\n' + objs + text[end:]
        print('  %s 插入 %d 个院墙/院门 rect' % (fid, len(yard_objects())))

    # 3) 三个热点挪到门前 + 重写（每个热点五帧各一条 ⇒ 每个位置连做 5 次，
#    replace_hotspot 每次吃掉「最靠前的那一处未改」的旧坐标，正好按 a1..a5 顺序走）
    for i, (title, body) in enumerate(HOT):
        ox = (112 + i * 10) * TILE          # 旧坐标 gx112 / 122 / 132
        oy = 1456                            # gy45.5
        nx, ny = HOT_POS[i]
        for _ in range(5):
            text = replace_hotspot(text, ox, oy, nx * TILE + 16, ny * TILE + 16, title, body)

    after = json.loads(text)   # 语法自检：过不了就抛

    # 3.5) 删对象会在原地留空行；本文件是 indent=2 纯 JSON，本来一行空行都没有
    while re.search(r'\n[ \t]*\n', text):      # 一次 sub 只吃非重叠的两两，3 连空行要循环
        text = re.sub(r'\n[ \t]*\n', '\n', text)
    print('DBG blanks left', len(re.findall(r'\n\n', text)), 'len', len(text))
    assert '\n\n' not in text, '还有空行 @ %d: %r' % (
        text.find('\n\n'), text[max(0, text.find('\n\n') - 80):text.find('\n\n') + 40])
    after = json.loads(text)

    # 4) 结构断言
    assert len(after['frames']) == len(before['frames']) == 5
    for fb, fa in zip(before['frames'], after['frames']):
        ids = [s.get('id') for s in fa['shapes'] if s.get('type') == 'house']
        assert not [i for i in ids if str(i).startswith('empty_e')], (fa['id'], ids)
        walls = [s for s in fa['shapes'] if s.get('label') == '院墙']
        gates = [s for s in fa['shapes'] if s.get('label') == '院门']
        assert len(walls) == 8 and len(gates) == 3, (fa['id'], len(walls), len(gates))
        assert all(s.get('solid') is True for s in walls + gates), fa['id']
        assert all(s.get('type') == 'rect' for s in walls + gates), fa['id']
        assert len(fa['shapes']) == len(fb['shapes']) + 8, (fa['id'], len(fa['shapes']),
                                                           len(fb['shapes']))
        # 几何自检：北墙/南墙各一整条 31 格贯通，三个院门正好落在三院中线上
        span = [YARD_X[0] * TILE, 0, 31 * TILE, TILE]
        for row in (Y_TOP, Y_BOT):
            got = [list(s['rect']) for s in walls if s['rect'][1] == row * TILE]
            assert got == [[span[0], row * TILE, span[2], TILE]], (fa['id'], row, got)
        gx = sorted(s['rect'][0] for s in gates)
        assert gx == [(X + GATE_OFF) * TILE for X in YARD_X], (fa['id'], gx)
        hs = [h for h in fa['hotspots'] if h['title'].startswith('院门')]
        assert len(hs) == 3, (fa['id'], [h['title'] for h in fa['hotspots']])
        assert [h['pos'] for h in hs] == [[x * TILE + 16, y * TILE + 16]
                                          for x, y in HOT_POS], fa['id']

    print('LINES', len(raw.split('\n')), '->', len(text.split('\n')),
          'BYTES', len(raw.encode()), '->', len(text.encode()))
    if DRY:
        print('[dry] 不写盘')
        return
    io.open(P, 'w', encoding='utf-8', newline='\n').write(text)
    print('WROTE', P)


main()