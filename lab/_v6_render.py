# -*- coding: utf-8 -*-
"""v6 栅格预览（设计用）：a1/a5 全图 + 东北角放大，看实心/道路/房屋/热点。
用法: python lab/_v6_render.py [--out lab/_design]
"""
import json
import os
import sys

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402

TILE, GW, GH = 32, 150, 112
OUT = os.path.join(ROOT, 'lab', '_design')
os.makedirs(OUT, exist_ok=True)

d = json.load(open(os.path.join(ROOT, 'data', 'frames.json'), encoding='utf-8'))
houses = {h['id']: h for h in json.load(open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}
npc = json.load(open(os.path.join(ROOT, 'data', 'npc.json'), encoding='utf-8'))['npcs']


def dump_cells(fid):
    j = json.load(open(os.path.join(ROOT, 'lab', '_solids_%s.json' % fid), encoding='utf-8'))
    return V4._raster([tuple(r) for r in j['solid_rects']], True)


def draw(fid, x0=0, y0=0, x1=GW, y1=GH, px=8, name=None):
    f = [x for x in d['frames'] if x['id'] == fid][0]
    blocked = dump_cells(fid)
    road = V4.cells_center(f['shapes'], require_solid=False) - blocked
    lot = set()
    for sd in f['shapes']:
        if sd.get('type') != 'house':
            continue
        hd = houses[sd['id']]
        lx, ly, lx1, ly1 = hd['lot']
        px0 = sd['pos'][0] // TILE + lx
        py0 = sd['pos'][1] // TILE + ly
        for gy in range(py0, py0 + ly1 - ly + 1):
            for gx in range(px0, px0 + lx1 - lx + 1):
                lot.add((gx, gy))
    W, H = (x1 - x0) * px, (y1 - y0) * px
    im = Image.new('RGB', (W, H), (238, 234, 222))
    dr = ImageDraw.Draw(im)
    for gy in range(y0, y1):
        for gx in range(x0, x1):
            c = None
            if (gx, gy) in blocked:
                c = (90, 84, 74)
            elif (gx, gy) in road:
                c = (214, 190, 140)
            elif (gx, gy) in lot:
                c = (196, 214, 232)
            if c:
                dr.rectangle([(gx - x0) * px, (gy - y0) * px, (gx - x0 + 1) * px - 1, (gy - y0 + 1) * px - 1], fill=c)
    for gy in range(y0, y1 + 1):
        if gy % 10 == 0:
            dr.line([0, (gy - y0) * px, W, (gy - y0) * px], fill=(150, 150, 150))
            dr.text((2, (gy - y0) * px + 1), 'y%d' % gy, fill=(120, 60, 0))
    for gx in range(x0, x1 + 1):
        if gx % 10 == 0:
            dr.line([(gx - x0) * px, 0, (gx - x0) * px, H], fill=(150, 150, 150))
            dr.text(((gx - x0) * px + 1, 1), 'x%d' % gx, fill=(120, 60, 0))
    for sd in f['shapes']:
        if sd.get('type') != 'house':
            continue
        hd = houses[sd['id']]
        lx, ly, lx1, ly1 = hd['lot']
        a = (sd['pos'][0] // TILE + lx - x0) * px
        b = (sd['pos'][1] // TILE + ly - y0) * px
        c2 = (sd['pos'][0] // TILE + lx1 + 1 - x0) * px
        d2 = (sd['pos'][1] // TILE + ly1 + 1 - y0) * px
        dr.rectangle([a, b, c2 - 1, d2 - 1], outline=(20, 80, 200), width=2)
        dr.text((a + 3, b + 2), sd['id'][:10], fill=(20, 20, 140))
    for h in f['hotspots']:
        cx = (h['pos'][0] // TILE - x0) * px + px // 2
        cy = (h['pos'][1] // TILE - y0) * px + px // 2
        dr.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], outline=(200, 30, 30), width=2)
    for n in npc:
        if n['frame'] != fid:
            continue
        cx = (n['pos'][0] // TILE - x0) * px + px // 2
        cy = (n['pos'][1] // TILE - y0) * px + px // 2
        dr.rectangle([cx - 2, cy - 2, cx + 2, cy + 2], fill=(20, 150, 60))
    sx = (d['start_pos'][0] // TILE - x0) * px
    sy = (d['start_pos'][1] // TILE - y0) * px
    if 0 <= sx < W and 0 <= sy < H:
        dr.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(180, 0, 180))
    p = os.path.join(OUT, name or ('%s.png' % fid))
    im.save(p)
    print('IMG', p, im.size)
    return p


for fid in ('a1_1926', 'a5_2026'):
    draw(fid)
    draw(fid, 95, 5, 150, 55, 14, '%s_ne.png' % fid)
    draw(fid, 95, 25, 145, 55, 20, '%s_ne_zoom.png' % fid)