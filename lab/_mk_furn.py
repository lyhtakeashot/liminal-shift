#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_mk_furn.py — SHIFT 家具贴图参数化生成器（art-furn / 2026-11-29）

画布 = w*32 x (h*32+32)。物体底边贴画布底边，1px 深色描边，2~3 档平色，
禁渐变/抗锯齿，单张 <=12 色，不写字（只有纯色块暗示文字）。

用法:
  python _mk_furn.py gen      [--only 名字1,名字2]
  python _mk_furn.py sheet    [输出png]
  python _mk_furn.py verify
  python _mk_furn.py report
"""
import json
import math
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILE = 32
# 绘制缩放：模板在 (tw*32/k) × ((th*32+32)/k) 的逻辑画布上作画，再按 k 倍放大成
# 真实画布。k=2 让家具占到格子的大部分（对标既有 props 的中位不透明率 0.33）。
K = 2
OUT_DIR = os.path.join(ROOT, "assets", "village", "props2")
EXTRA_DIR = os.path.join(ROOT, "_ref", "art", "_assets_extra")
EXTRA_JSON = os.path.join(EXTRA_DIR, "props_extra.json")
HOUSES = os.path.join(ROOT, "_ref", "houses", "houses_data.json")
BASE_MANIFEST = os.path.join(ROOT, "_ref", "art", "_assets_a1a3", "_a1a3_assets.json")
LAB = os.path.join(ROOT, "lab")
MISS_TXT = os.path.join(LAB, "_furn_miss.txt")


# ---------------------------------------------------------------- 颜色
def C(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


SHADOW = (20, 18, 14, 80)

PAL = {
    "wood": dict(o=C("#3D2B14"), d=C("#5F4423"), b=C("#836038"), m=C("#A2763F"),
                 l=C("#C39A52"), h=C("#E0BD76"), paper=C("#F0E6C8")),
    "lac": dict(o=C("#2B1412"), d=C("#5A3234"), b=C("#8A4340"), m=C("#B35F4A"),
                l=C("#CF7A63"), h=C("#E4A08C"), paper=C("#F0E6C8")),
    "stone": dict(o=C("#3B3630"), d=C("#57493C"), b=C("#7A6B5A"), m=C("#A5A196"),
                  l=C("#C4C0B4"), h=C("#DEDAD0"), paper=C("#EFEDE6")),
    "metal": dict(o=C("#1C1C24"), d=C("#3A3A50"), b=C("#5A5E72"), m=C("#8A8EA0"),
                  l=C("#B0B4C4"), h=C("#D0D4E0"), paper=C("#E8ECF4")),
    "grey": dict(o=C("#26262B"), d=C("#45454C"), b=C("#6E6E75"), m=C("#8E8E96"),
                 l=C("#B4B4BC"), h=C("#D2D2DA"), paper=C("#EDEDF0")),
    "sand": dict(o=C("#6B5537"), d=C("#A98B62"), b=C("#C9A876"), m=C("#DFC192"),
                 l=C("#F0DCB4"), h=C("#F8EDD2"), paper=C("#FBF4E2")),
    "bag": dict(o=C("#4E4436"), d=C("#8C7B5E"), b=C("#A8947A"), m=C("#C0AE96"),
                l=C("#D8CAB4"), h=C("#EDE3D2"), paper=C("#F6F0E4")),
    "white": dict(o=C("#6E6C68"), d=C("#9C9A94"), b=C("#C2C0B8"), m=C("#DCDAD2"),
                  l=C("#EDEBE4"), h=C("#FAF8F2"), paper=C("#FFFFFF")),
    "crate": dict(o=C("#4A3418"), d=C("#7A5429"), b=C("#9C7836"), m=C("#B98F45"),
                  l=C("#D2AB6A"), h=C("#E8C88E"), paper=C("#F4E4C4")),
    "green": dict(o=C("#1B3320"), d=C("#2F4A2E"), b=C("#4A6B3E"), m=C("#6B8C4E"),
                  l=C("#8FB768"), h=C("#B8D890"), paper=C("#DCF0C0")),
    "blue": dict(o=C("#10222F"), d=C("#1F4557"), b=C("#2F6E85"), m=C("#3F92AC"),
                 l=C("#63BCD2"), h=C("#9ADCEA"), paper=C("#D8F2F8")),
    "red": dict(o=C("#38141A"), d=C("#6B2229"), b=C("#9C3238"), m=C("#C24A46"),
                l=C("#DC7268"), h=C("#EEA69A"), paper=C("#F8DCD4")),
    "dark": dict(o=C("#0F1014"), d=C("#1F2230"), b=C("#2F3542"), m=C("#455066"),
                 l=C("#6B7790"), h=C("#98A4B8"), paper=C("#D8DEE8")),
    "yellow": dict(o=C("#3A2A08"), d=C("#7A5C10"), b=C("#B08A18"), m=C("#D8AE24"),
                   l=C("#EDC845"), h=C("#F8E488"), paper=C("#FDF6CC")),
    "cloth": dict(o=C("#3A2B3A"), d=C("#5E4560"), b=C("#8A6590"), m=C("#AE86AE"),
                  l=C("#C8A8C6"), h=C("#E0CCDE"), paper=C("#F2E8F0")),
    "paper": dict(o=C("#7A6A4A"), d=C("#B4A682"), b=C("#D2C6A2"), m=C("#E4DABA"),
                  l=C("#F0E6C8"), h=C("#FBF4E4"), paper=C("#FFFFFF")),
}

ACCENTS = [C("#B35F4A"), C("#74843F"), C("#3A3A50"), C("#C39A52")]


# ---------------------------------------------------------------- 画笔
class Pen(object):
    def __init__(self, tw, th, k=1):
        self.tw, self.th, self.k = tw, th, k
        self.W = (tw * TILE) // k
        self.H = (th * TILE + TILE) // k
        self.im = Image.new("RGBA", (tw * TILE, th * TILE + TILE), (0, 0, 0, 0))
        self.px = self.im.load()

    def put(self, x, y, c):
        x = int(x)
        y = int(y)
        # 水平内缩 1 逻辑像素（=2px 成品），既贴合既有 props 的 W-4 留白惯例，
        # 又保证左右四个角永远透明（F2）。
        if 1 <= x < self.W - 1 and 0 <= y < self.H:
            k = self.k
            if k == 1:
                self.px[x, y] = c
            else:
                for dy in range(k):
                    for dx in range(k):
                        self.px[x * k + dx, y * k + dy] = c

    def get(self, x, y):
        x = int(x)
        y = int(y)
        if 0 <= x < self.W and 0 <= y < self.H:
            return self.px[x * self.k, y * self.k]
        return (0, 0, 0, 0)

    def empty(self, x, y):
        return self.get(x, y)[3] == 0

    def fill(self, x, y, w, h, c):
        x, y, w, h = int(round(x)), int(round(y)), int(round(w)), int(round(h))
        for yy in range(max(0, y), min(self.H, y + h)):
            for xx in range(max(0, x), min(self.W, x + w)):
                self.put(xx, yy, c)

    def frame(self, x, y, w, h, c):
        self.fill(x, y, w, 1, c)
        self.fill(x, y + h - 1, w, 1, c)
        self.fill(x, y, 1, h, c)
        self.fill(x + w - 1, y, 1, h, c)

    def hline(self, x, y, w, c):
        self.fill(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.fill(x, y, 1, h, c)


def ell(p, cx, cy, rx, ry, c, only_empty=False):
    for yy in range(int(cy - ry - 0.5), int(cy + ry + 1.5)):
        for xx in range(int(cx - rx - 0.5), int(cx + rx + 1.5)):
            dx = (xx - cx) / max(rx, 0.5)
            dy = (yy - cy) / max(ry, 0.5)
            if dx * dx + dy * dy <= 1.0:
                if not only_empty or p.empty(xx, yy):
                    p.put(xx, yy, c)


def disc(p, cx, cy, r, pal, ry=None):
    ry = r if ry is None else ry
    ell(p, cx, cy, r + 0.7, ry + 0.7, pal["o"])
    ell(p, cx, cy, r, ry, pal["b"])
    ell(p, cx - r * 0.25, cy - ry * 0.3, r * 0.5, ry * 0.45, pal["l"])


def sh(p, cx, cy, rx, ry):
    """底部半透明投影（只在空像素上画）；限制宽度保证四角透明"""
    rx = max(1, min(rx, p.W // 2 - 2))
    ry = max(1, min(ry, p.H // 2 - 2))
    ell(p, cx, cy, rx, ry, SHADOW, only_empty=True)


def panel(p, x, y, w, h, pal, top=4, doors=0, handle=True):
    """通用立柜：顶面亮带 + 前立面 + 描边 + 门缝"""
    t = min(top, max(2, h - 2))
    p.fill(x, y, w, t, pal["l"])
    p.hline(x + 1, y, max(0, w - 2), pal["h"])
    p.hline(x, y + t - 1, w, pal["b"])
    p.fill(x, y + t, w, h - t, pal["b"])
    p.vline(x + w - 1, y + t, h - t, pal["d"])
    p.hline(x, y + h - 1, w, pal["d"])
    if doors >= 2:
        for i in range(1, doors):
            sx = x + w * i // doors
            p.vline(sx, y + t, h - t, pal["o"])
        if handle:
            for i in range(doors):
                hx = x + w * (2 * i + 1) // (2 * doors)
                my = y + t + (h - t) // 2 - 1
                p.vline(hx - 1, my, 3, pal["l"])
                p.put(hx - 1, my, pal["o"])
    elif handle and doors == 1:
        hx = x + w - 5
        my = y + t + (h - t) // 2 - 1
        p.fill(hx, my, 3, 1, pal["l"])
        p.put(hx + 2, my, pal["o"])
    p.frame(x, y, w, h, pal["o"])


def legs(p, x0, x1, ytop, ybot, pal, n=2, w=3):
    for i in range(n):
        if n == 1:
            lx = x0 + (x1 - x0 - w) // 2
        else:
            lx = x0 + (x1 - x0 - w) * i // (n - 1)
        p.fill(lx, ytop, w, ybot - ytop, pal["d"])
        p.vline(lx + w - 1, ytop, ybot - ytop, pal["o"])


def paper_marks(p, x, y, w, h, pal, rows=3, indent=0):
    """纸面暗示文字：横向短色条（不写字）"""
    for r in range(rows):
        yy = y + 2 + r * max(2, h // (rows + 1))
        if yy >= y + h - 1:
            break
        seg = w - 4 - (indent if r % 2 else 0)
        if seg < 2:
            continue
        p.fill(x + 2 + (indent if r % 2 else 0), yy, seg, 1, pal["d"])


# ---------------------------------------------------------------- 模板
def t_desk(p, pal, d):
    """桌（课桌/办公桌/图纸桌）"""
    W, H = p.W, p.H
    x = 2
    bw = W - 4
    top_h = 7 if p.th == 1 else 9
    leg_h = 12 + 4 * (p.th - 1)
    apron = 6
    oh = min(H - 2, top_h + apron + leg_h)
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2 + 1, 2)
    p.fill(x, y, bw, top_h, pal["m"])
    p.hline(x + 1, y, bw - 2, pal["h"])
    p.hline(x, y + top_h - 1, bw, pal["b"])
    p.fill(x + 2, y + top_h, bw - 4, apron, pal["d"])
    p.hline(x + 2, y + top_h, bw - 4, pal["b"])
    if d.get("drawer"):
        dw = min(bw - 12, 18)
        dx = x + (bw - dw) // 2
        p.fill(dx, y + top_h + 1, dw, apron - 3, pal["b"])
        p.hline(dx + 2, y + top_h + 2, dw - 4, pal["o"])
        p.fill(dx + dw // 2 - 2, y + top_h + 3, 4, 1, pal["l"])
    if d.get("blueprint"):
        p.fill(x + 4, y + 1, bw - 14, top_h - 3, C("#7FA8C8"))
        p.hline(x + 5, y + 2, bw - 16, C("#C8DCE8"))
        p.hline(x + 5, y + 4, bw - 18, C("#C8DCE8"))
        p.frame(x + 4, y + 1, bw - 14, top_h - 3, C("#3A5570"))
    legs(p, x + 2, x + bw - 2, y + top_h + apron, H - 1, pal, n=2, w=3)
    p.frame(x, y, bw, top_h, pal["o"])
    p.frame(x + 2, y + top_h, bw - 4, apron, pal["o"])


def t_podium(p, pal, d):
    """讲台：宽台面 + 前面板 + 底座"""
    W, H = p.W, p.H
    bw = W - 8
    x = 4
    oh = min(H - 2, int(H * 0.62))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2 + 1, 2)
    top_h = 8
    p.fill(x, y, bw, top_h, pal["m"])
    p.hline(x + 1, y, bw - 2, pal["h"])
    p.hline(x, y + top_h - 1, bw, pal["b"])
    p.frame(x, y, bw, top_h, pal["o"])
    px, pw = x + 6, bw - 12
    ph = oh - top_h - 4
    py = y + top_h
    p.fill(px, py, pw, ph, pal["b"])
    p.hline(px, py, pw, pal["m"])
    p.vline(px + 2, py + 2, ph - 4, pal["d"])
    p.vline(px + pw - 3, py + 2, ph - 4, pal["d"])
    p.frame(px + 5, py + 3, pw - 10, ph - 8, pal["d"])
    p.hline(px + 6, py + 4, pw - 12, pal["l"])
    p.frame(px, py, pw, ph, pal["o"])
    p.fill(x + 1, H - 4, bw - 2, 3, pal["d"])
    p.hline(x + 1, H - 4, bw - 2, pal["o"])


def t_counter(p, pal, d):
    """柜台（收银台/剪彩台/服务台）"""
    W, H = p.W, p.H
    bw = W - 4
    x = 2
    oh = min(H - 2, 26 + 4 * p.th)
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    top_h = 6
    p.fill(x, y, bw, top_h, pal["m"])
    p.hline(x + 1, y, bw - 2, pal["h"])
    p.hline(x, y + top_h - 1, bw, pal["b"])
    p.frame(x, y, bw, top_h, pal["o"])
    py = y + top_h
    p.fill(x + 2, py, bw - 4, oh - top_h - 3, pal["b"])
    if d.get("cloth"):
        p.fill(x + 2, py, bw - 4, oh - top_h - 3, pal["m"])
        p.hline(x + 2, py, bw - 4, pal["l"])
        for i in range(3, bw - 4, 7):
            p.vline(x + i, py + 2, oh - top_h - 6, pal["b"])
    else:
        for i in range(1, 3):
            p.vline(x + 2 + (bw - 4) * i // 3, py + 2, oh - top_h - 6, pal["d"])
        p.hline(x + 4, py + 2, bw - 8, pal["m"])
    p.frame(x + 2, py, bw - 4, oh - top_h - 3, pal["o"])
    p.fill(x + 1, H - 3, bw - 2, 2, pal["d"])
    if d.get("register"):
        rx = x + bw - 22
        p.fill(rx, y - 9, 16, 9, PAL["grey"]["b"])
        p.hline(rx, y - 9, 16, PAL["grey"]["l"])
        p.frame(rx, y - 9, 16, 9, PAL["grey"]["o"])
        p.fill(rx + 2, y - 7, 6, 2, PAL["grey"]["h"])
        p.fill(rx + 10, y - 7, 4, 4, PAL["grey"]["d"])


def t_cabinet(p, pal, d):
    """立柜（衣柜/橱柜/书柜/电视柜/老货柜）"""
    W, H = p.W, p.H
    bw = min(W - 4, 26 + 6 * p.tw)
    x = (W - bw) // 2
    oh = min(H - 4, 26 + 18 * (p.th - 1) + (8 if d.get("tall") else 0))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    nd = d.get("doors", 2)
    panel(p, x, y, bw, oh, pal, top=5, doors=nd)
    if d.get("mirror"):
        mh = min(18, oh - 14)
        mw = max(8, bw - 10)
        p.fill(x + 5, y + 8, mw, mh, PAL["metal"]["m"])
        p.frame(x + 5, y + 8, mw, mh, PAL["metal"]["o"])
        p.hline(x + 7, y + 9, mw - 6, PAL["metal"]["h"])
    if d.get("tv"):
        tw2 = min(bw - 8, 22)
        tx = x + (bw - tw2) // 2
        p.fill(tx, y - 12, tw2, 12, PAL["grey"]["d"])
        p.fill(tx + 2, y - 10, tw2 - 4, 8, PAL["dark"]["b"])
        p.hline(tx + 3, y - 9, tw2 - 8, PAL["dark"]["l"])
        p.frame(tx, y - 12, tw2, 12, PAL["grey"]["o"])
    if d.get("shelf_front"):
        for i in range(3):
            yy = y + 10 + i * max(6, (oh - 16) // 3)
            p.hline(x + 3, yy, bw - 6, pal["d"])


def t_metal(p, pal, d):
    """铁皮柜（文件柜/储物柜/档案柜）"""
    W, H = p.W, p.H
    bw = min(W - 4, 24 + 8 * p.tw)
    x = (W - bw) // 2
    oh = min(H - 4, 24 + 18 * (p.th - 1))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    p.fill(x, y, bw, oh, pal["b"])
    p.hline(x + 1, y, bw - 2, pal["l"])
    p.vline(x + 1, y, oh, pal["m"])
    p.frame(x, y, bw, oh, pal["o"])
    n = d.get("drawers", 3 if p.th >= 2 else 2)
    dh = (oh - 4) // n
    for i in range(n):
        dy = y + 2 + i * dh
        if dy + dh - 2 > y + oh - 2:
            break
        p.fill(x + 2, dy, bw - 4, dh - 2, pal["m"])
        p.hline(x + 2, dy, bw - 4, pal["l"])
        p.hline(x + 2, dy + dh - 3, bw - 4, pal["d"])
        p.fill(x + bw // 2 - 3, dy + dh // 2 - 1, 6, 1, pal["o"])
        p.fill(x + bw - 6, dy + 2, 2, dh - 6, pal["d"])


def t_safe(p, pal, d):
    """保险柜/保险箱"""
    W, H = p.W, p.H
    bw = min(W - 6, 22 + 4 * p.tw)
    x = (W - bw) // 2
    oh = min(H - 4, 22 + 16 * (p.th - 1))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    p.fill(x, y, bw, oh, pal["d"])
    p.hline(x + 1, y, bw - 2, pal["m"])
    p.frame(x, y, bw, oh, pal["o"])
    p.fill(x + 3, y + 3, bw - 6, oh - 6, pal["b"])
    p.frame(x + 3, y + 3, bw - 6, oh - 6, pal["o"])
    p.hline(x + 4, y + 4, bw - 8, pal["l"])
    cx = x + bw // 2
    cy = y + oh // 2 + 1
    disc(p, cx, cy - 3, 4, pal, 4)
    p.put(cx, cy - 6, pal["h"])
    p.put(cx, cy - 1, pal["o"])
    p.fill(x + bw - 9, cy - 1, 2, 5, pal["l"])
    p.fill(x + bw - 9, cy - 1, 2, 1, pal["h"])
    for i in (0, 1):
        p.fill(x + 4, y + 6 + i * (oh - 14), 2, 3, pal["m"])


def t_shelf(p, pal, d):
    """开放货架（带货物）"""
    W, H = p.W, p.H
    bw = min(W - 6, 24 + 8 * p.tw)
    x = (W - bw) // 2
    oh = min(H - 6, 30 + 16 * (p.th - 1))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    inner = bw - 6
    p.fill(x + 3, y + 3, inner, oh - 6, pal["o"])
    p.fill(x, y, 3, oh, pal["m"])
    p.fill(x + bw - 3, y, 3, oh, pal["d"])
    p.vline(x, y, oh, pal["o"])
    p.vline(x + bw - 1, y, oh, pal["o"])
    p.vline(x + 2, y, oh, pal["b"])
    p.hline(x, y, bw, pal["h"])
    p.hline(x, y + oh - 1, bw, pal["o"])
    n = d.get("rows", 3)
    acc = d.get("acc", ACCENTS)
    step = (oh - 8) // n
    for i in range(n):
        sy = y + 5 + i * step
        if sy + 2 >= y + oh - 2:
            break
        p.fill(x + 2, sy + step - 3, bw - 4, 3, pal["b"])
        p.hline(x + 2, sy + step - 3, bw - 4, pal["l"])
        if d.get("goods", True):
            gy = sy + step - 3
            bh = max(3, step - 4)
            gx = x + 3
            gi = i
            while gx < x + bw - 3:
                gw = 1 + ((gi * 5 + i * 3) % 2)
                if gx + gw > x + bw - 3:
                    break
                gh = max(2, bh - ((gi * 3 + i) % 2))
                p.fill(gx, gy - gh, gw, gh, acc[(gi + i) % len(acc)])
                p.put(gx, gy - gh, pal["l"])
                p.put(gx, gy - 1, pal["d"])
                gx += gw
                gi += 1
    p.fill(x, y, bw, 3, pal["m"])
    p.hline(x + 1, y, bw - 2, pal["h"])
    p.frame(x, y, bw, 3, pal["o"])


def t_shelf_wrap(p, pal, d):
    """未拆封货架（塑料膜捆着的立柱/板材）"""
    W, H = p.W, p.H
    bw = min(W - 6, 24)
    x = (W - bw) // 2
    oh = min(H - 4, 34 + 12 * (p.th - 1))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    film = C("#C8D8DC")
    film_d = C("#8CA8B0")
    p.fill(x + 2, y + 4, bw - 4, oh - 8, pal["d"])
    for i in range(0, bw - 6, 5):
        p.fill(x + 3 + i, y + 6, 3, oh - 12, pal["b"])
        p.hline(x + 3 + i, y + 6, 3, pal["m"])
    p.fill(x + 1, y + 3, bw - 2, oh - 6, film)
    p.vline(x + 1, y + 3, oh - 6, film_d)
    p.vline(x + bw - 2, y + 3, oh - 6, film_d)
    p.hline(x + 1, y + 3, bw - 2, PAL["white"]["paper"])
    p.hline(x + 1, y + oh - 4, bw - 2, film_d)
    for i in range(6, oh - 8, 9):
        p.hline(x + 3, y + i, bw - 6, film_d)
    p.frame(x + 1, y + 3, bw - 2, oh - 6, film_d)
    p.fill(x + bw // 2 - 1, y + 2, 2, oh - 4, C("#6B5A2E"))


def t_bin(p, pal, d):
    """垃圾桶（含四色分类）"""
    W, H = p.W, p.H
    bw = 22
    x = (W - bw) // 2
    oh = 34
    y = H - oh - 1
    sh(p, W // 2, H - 1, bw // 2 + 1, 2)
    for i in range(oh - 8):
        yy = y + 8 + i
        inset = 1 if i > (oh - 8) // 2 else 0
        p.fill(x + 1 + inset, yy, bw - 2 - inset * 2, 1, pal["b"])
    p.fill(x + 3, y + 10, 3, oh - 14, pal["l"])
    p.fill(x + bw - 6, y + 10, 2, oh - 14, pal["d"])
    p.vline(x + 1, y + 8, oh - 8, pal["o"])
    p.vline(x + bw - 2, y + 8, oh - 8, pal["o"])
    p.hline(x + 2, y + oh - 1, bw - 4, pal["o"])
    p.fill(x, y, bw, 8, pal["m"])
    p.hline(x + 1, y, bw - 2, pal["h"])
    p.frame(x, y, bw, 8, pal["o"])
    p.hline(x + 2, y + 7, bw - 4, pal["d"])
    p.fill(x + bw // 2 - 3, y - 2, 6, 2, pal["o"])
    p.hline(x + bw // 2 - 2, y - 2, 4, pal["h"])
    p.fill(x - 1, y + 14, 2, 4, pal["o"])
    p.fill(x + bw - 1, y + 14, 2, 4, pal["o"])
    cy = y + 22
    p.hline(x + bw // 2 - 3, cy, 6, pal["h"])
    p.put(x + bw // 2 - 3, cy + 1, pal["h"])
    p.put(x + bw // 2 + 2, cy + 1, pal["h"])
    p.put(x + bw // 2, cy - 2, pal["h"])


def box(p, x, y, w, h, pal, brace=False, lid=False, tape=False):
    p.fill(x, y + 4, w, h - 4, pal["b"])
    p.fill(x, y, w, 4, pal["m"])
    p.hline(x + 1, y, w - 2, pal["l"])
    p.vline(x, y, h, pal["o"])
    p.vline(x + w - 1, y, h, pal["o"])
    p.hline(x, y, w, pal["o"])
    p.hline(x, y + h - 1, w, pal["o"])
    p.hline(x, y + 4, w, pal["o"])
    if brace:
        for i in range(1, min(w, h) - 5):
            p.put(x + i, y + 4 + i, pal["d"])
        p.put(x + 2, y + 5, pal["m"])
    if tape:
        p.fill(x + w // 2 - 1, y, 2, h, pal["d"])


def t_crate(p, pal, d):
    """木箱 / 纸箱 / 货箱"""
    W, H = p.W, p.H
    oh = min(H - 4, 22 + 8 * (p.th - 1))
    bw = min(W - 6, 26 + 10 * (p.tw - 1))
    x = (W - bw) // 2
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    box(p, x, y, bw, oh, pal, brace=d.get("brace", True), lid=True)


def t_crate_stack(p, pal, d):
    W, H = p.W, p.H
    sh(p, W // 2, H - 1, W // 2, 2)
    box(p, 3, H - 26, 26, 26, pal, brace=True)
    box(p, 24, H - 34, 22, 22, pal, brace=True)
    box(p, 14, H - 46, 20, 20, pal, brace=True)


def t_appliance(p, pal, d):
    """电器"""
    v = d.get("v", "box")
    W, H = p.W, p.H
    sh(p, W // 2, H - 1, 12, 2)
    if v == "pc":
        bw, bh = 22, 15
        x = (W - bw) // 2
        y = H - 30
        p.fill(x, y, bw, bh, pal["d"])
        p.fill(x + 2, y + 2, bw - 4, bh - 5, PAL["dark"]["b"])
        p.hline(x + 3, y + 3, bw - 8, PAL["dark"]["l"])
        p.frame(x, y, bw, bh, pal["o"])
        p.fill(x + 2, y + bh, bw - 4, 3, pal["b"])
        p.fill(x + bw // 2 - 1, y + bh + 3, 2, 4, pal["d"])
        p.fill(x + bw // 2 - 5, y + bh + 6, 10, 2, pal["b"])
        p.fill(x + 3, H - 8, bw - 6, 4, PAL["grey"]["b"])
        p.hline(x + 4, H - 7, bw - 8, PAL["grey"]["l"])
        p.frame(x + 3, H - 8, bw - 6, 4, PAL["grey"]["o"])
    elif v == "tv":
        bw, bh = 24, 15
        x = (W - bw) // 2
        y = H - 28
        p.fill(x, y, bw, bh, pal["d"])
        p.fill(x + 2, y + 2, bw - 4, bh - 5, PAL["dark"]["b"])
        p.hline(x + 3, y + 3, bw - 8, PAL["dark"]["l"])
        p.frame(x, y, bw, bh, pal["o"])
        p.fill(x + bw // 2 - 3, y + bh, 6, 3, pal["b"])
        p.fill(x + bw // 2 - 8, y + bh + 3, 16, 2, pal["b"])
        p.hline(x + bw // 2 - 8, y + bh + 3, 16, pal["o"])
        p.put(x + bw - 5, y + bh - 3, PAL["red"]["m"])
    elif v == "printer":
        bw, bh = 24, 14
        x = (W - bw) // 2
        y = H - 20
        p.fill(x, y, bw, bh, pal["b"])
        p.hline(x + 1, y, bw - 2, pal["l"])
        p.frame(x, y, bw, bh, pal["o"])
        p.fill(x + 3, y + 3, bw - 6, 3, pal["o"])
        p.fill(x + 5, y + 1, bw - 10, 6, PAL["white"]["h"])
        p.hline(x + 5, y + 1, bw - 10, PAL["white"]["paper"])
        p.hline(x + 7, y + 4, bw - 14, PAL["white"]["d"])
        p.fill(x + 3, y + 8, bw - 6, 3, pal["d"])
        p.fill(x + bw - 4, y + 3, 2, 2, PAL["red"]["b"])
    elif v == "washer":
        bw, bh = 24, 26
        x = (W - bw) // 2
        y = H - bh - 1
        p.fill(x, y, bw, bh, PAL["white"]["b"])
        p.hline(x + 1, y, bw - 2, PAL["white"]["h"])
        p.frame(x, y, bw, bh, PAL["white"]["o"])
        p.fill(x + 3, y + 3, bw - 6, 3, PAL["white"]["m"])
        p.fill(x + bw - 6, y + 3, 3, 3, PAL["blue"]["m"])
        disc(p, x + bw // 2, y + bh // 2 + 3, 6, PAL["metal"], 6)
        ell(p, x + bw // 2, y + bh // 2 + 3, 4, 4, PAL["white"]["l"])
    elif v == "fridge":
        bw, bh = 22, 40
        x = (W - bw) // 2
        y = H - bh - 1
        p.fill(x, y, bw, bh, PAL["white"]["m"])
        p.hline(x + 1, y, bw - 2, PAL["white"]["paper"])
        p.vline(x + 1, y, bh, PAL["white"]["l"])
        p.vline(x + bw - 2, y, bh, PAL["white"]["d"])
        p.frame(x, y, bw, bh, PAL["grey"]["o"])
        p.hline(x + 1, y + 13, bw - 2, PAL["grey"]["d"])
        p.fill(x + bw - 5, y + 4, 2, 6, PAL["grey"]["b"])
        p.fill(x + bw - 5, y + 18, 2, 8, PAL["grey"]["b"])
        p.fill(x + 3, y + 24, 4, 5, PAL["blue"]["m"])
    elif v == "ac":
        bw, bh = 18, 46
        x = (W - bw) // 2
        y = H - bh - 1
        p.fill(x, y, bw, bh, PAL["white"]["m"])
        p.vline(x + 1, y, bh, PAL["white"]["h"])
        p.vline(x + bw - 2, y, bh, PAL["white"]["d"])
        p.frame(x, y, bw, bh, PAL["grey"]["o"])
        ell(p, x + bw // 2, y + 10, 6, 4, PAL["grey"]["b"])
        for i in range(4):
            p.hline(x + 3, y + 22 + i * 5, bw - 6, PAL["grey"]["d"])
        p.fill(x + 4, y + bh - 6, bw - 8, 2, PAL["grey"]["b"])
    elif v == "water":
        bw, bh = 22, 22
        x = (W - bw) // 2
        y = H - bh - 1
        p.fill(x + 5, y - 12, bw - 10, 12, PAL["blue"]["l"])
        p.fill(x + 6, y - 11, 3, 10, PAL["blue"]["h"])
        p.frame(x + 5, y - 12, bw - 10, 12, PAL["blue"]["o"])
        p.fill(x + 7, y - 1, bw - 14, 2, PAL["blue"]["d"])
        p.fill(x, y, bw, bh, PAL["white"]["b"])
        p.frame(x, y, bw, bh, PAL["white"]["o"])
        p.fill(x + 3, y + 4, 4, 4, PAL["red"]["m"])
        p.fill(x + bw - 8, y + 4, 4, 4, PAL["blue"]["m"])
        p.fill(x + 4, y + 13, bw - 8, 2, PAL["grey"]["d"])
        p.fill(x + bw // 2 - 2, y + bh - 3, 4, 2, PAL["grey"]["o"])
    elif v == "phone":
        bw, bh = 20, 13
        x = (W - bw) // 2
        y = H - 30
        p.fill(x, y, bw, bh, pal["b"])
        p.hline(x + 1, y, bw - 2, pal["l"])
        p.frame(x, y, bw, bh, pal["o"])
        p.hline(x + 2, y + 2, bw - 4, pal["o"])
        p.put(x + 2, y + 1, pal["o"])
        p.put(x + bw - 3, y + 1, pal["o"])
        for i in range(3):
            for j in range(3):
                p.put(x + 5 + i * 3, y + 6 + j * 2, pal["h"])
        p.fill(x + 2, y + bh - 1, 3, 1, pal["d"])
    elif v == "mixer":
        bw, bh = W - 8, 26
        x = 4
        y = H - bh - 1
        for i in range(10):
            p.fill(x + i, y + i, bw - 2 * i, 2, PAL["metal"]["b"])
        p.hline(x, y + 10, bw, PAL["metal"]["o"])
        p.fill(x + 4, y + 11, bw - 8, bh - 15, PAL["yellow"]["b"])
        p.hline(x + 4, y + 11, bw - 8, PAL["yellow"]["m"])
        p.frame(x + 4, y + 11, bw - 8, bh - 15, PAL["yellow"]["o"])
        for i in range(4, bw - 8, 6):
            p.fill(x + i, y + 13, 3, bh - 20, PAL["dark"]["o"])
        disc(p, x + 6, y + bh - 3, 3, PAL["grey"])
        disc(p, x + bw - 7, y + bh - 3, 3, PAL["grey"])
    else:
        t_crate(p, pal, d)


def t_pile(p, pal, d):
    """料堆：沙/石/袋/砖/瓷砖/钢筋/木料/煤球/混合"""
    W, H = p.W, p.H
    v = d.get("v", "sand")
    bw = W - 2
    x = 1
    oh = min(H - 2, max(16, int(H * 0.7)))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    if v in ("sand", "stone", "mixed"):
        for i in range(oh):
            yy = y + i
            ins = i // 3
            ww = bw - ins * 2
            if ww <= 0:
                continue
            c = pal["b"] if i < oh * 0.6 else pal["d"]
            p.fill(x + ins, yy, ww, 1, c)
        p.hline(x + bw // 2 - 3, y, 6, pal["m"])
        for i in range(0, bw - 4, 3):
            px = x + 3 + i
            py = y + (oh * 2) // 3 + (i * 5) % 5
            p.put(px, py, pal["l"] if i % 2 else pal["o"])
            p.put(px + 1, py + 1, pal["l"])
        if v == "stone":
            for i in range(4):
                sx = x + 4 + i * (bw - 10) // 4
                sy = y + oh - 8 - (i % 2) * 3
                disc(p, sx, sy, max(2, bw // 10), PAL["stone"], max(2, bw // 12))
        if v == "mixed":
            for i in range(3):
                box(p, x + 4 + i * 8, y + oh - 12 - i * 2, 8, 6, pal, brace=False)
    elif v == "bags":
        bw2 = (bw - 2) // 2
        bh2 = max(4, oh // 4)
        for r in range(5):
            row = 2 if r < 4 else 1
            for i in range(row):
                bx = x + 1 + i * bw2 + (0 if r % 2 == 0 else bw2 // 2)
                by = y + oh - (r + 1) * bh2
                if bx + bw2 > x + bw + 1 or by < y:
                    continue
                p.fill(bx, by, bw2 - 1, bh2 - 1, pal["b"])
                p.hline(bx, by, bw2 - 1, pal["l"])
                p.hline(bx, by + bh2 - 2, bw2 - 1, pal["d"])
                p.frame(bx, by, bw2 - 1, bh2 - 1, pal["o"])
                p.hline(bx + 2, by + 2, max(2, bw2 // 2), pal["d"])
    elif v == "bricks":
        bh2 = max(4, oh // 6)
        rows = max(2, oh // bh2)
        for r in range(rows):
            by = y + oh - (r + 1) * bh2
            off = 0 if r % 2 == 0 else 5
            bx = x + off
            while bx < x + bw - 2:
                ww = min(10, x + bw - 1 - bx)
                if ww < 3:
                    break
                p.fill(bx, by, ww - 1, bh2 - 1, PAL["red"]["b"] if r % 2 else PAL["red"]["m"])
                p.hline(bx, by, ww - 1, PAL["red"]["l"])
                p.frame(bx, by, ww - 1, bh2 - 1, PAL["red"]["o"])
                bx += ww
    elif v == "tiles":
        bh2 = max(3, oh // 6)
        rows = max(3, oh // bh2)
        for r in range(rows):
            by = y + oh - (r + 1) * bh2
            if by < y:
                break
            p.fill(x + 1, by, bw - 2, bh2 - 1, PAL["white"]["b"] if r % 2 else PAL["white"]["m"])
            p.hline(x + 1, by, bw - 2, PAL["white"]["paper"])
            p.hline(x + 1, by + bh2 - 2, bw - 2, PAL["white"]["d"])
        p.vline(x + 1, y + oh - rows * bh2, rows * bh2, PAL["white"]["o"])
        p.vline(x + bw - 2, y + oh - rows * bh2, rows * bh2, PAL["white"]["o"])
    elif v == "rebar":
        for i in range(0, bw - 1, 2):
            p.vline(x + 1 + i, y + 2 + (i % 3), oh - 3 - (i % 3),
                    PAL["metal"]["m"] if i % 4 else PAL["metal"]["b"])
        for by in (y + oh // 3, y + oh * 2 // 3):
            p.hline(x, by, bw, PAL["grey"]["d"])
            p.hline(x, by + 1, bw, PAL["grey"]["o"])
        p.hline(x + 1, y + oh - 1, bw - 2, PAL["grey"]["o"])
        p.hline(x + 1, y + 1, bw - 2, PAL["grey"]["o"])
        p.vline(x, y, oh, PAL["grey"]["o"])
        p.vline(x + bw - 1, y, oh, PAL["grey"]["o"])
    elif v == "lumber":
        bh2 = max(3, oh // 6)
        rows = max(2, oh // bh2)
        for r in range(rows):
            by = y + oh - (r + 1) * bh2
            p.fill(x + 1, by, bw - 2, bh2 - 1, pal["b"] if r % 2 else pal["m"])
            p.hline(x + 1, by, bw - 2, pal["l"])
            p.hline(x + 1, by + bh2 - 2, bw - 2, pal["d"])
        p.vline(x + 1, y + oh - rows * bh2, rows * bh2, pal["o"])
        p.vline(x + bw - 2, y + oh - rows * bh2, rows * bh2, pal["o"])
        for i in range(3):
            disc(p, x + bw - 6, y + oh - 6 - i * 8, 2, pal, 2)
    elif v == "coal":
        r = max(2, bw // 5)
        cols = max(1, bw // (r * 2))
        rows = max(2, oh // (r + 1))
        p.fill(x + 1, y + oh // 2, bw - 2, oh // 2, PAL["dark"]["d"])
        for ri in range(rows):
            for ci in range(cols):
                cx = x + r + ci * (r * 2)
                cy = y + oh - r - ri * (r + 1)
                if cx + r > x + bw or cy - r < y:
                    continue
                ell(p, cx, cy, r, max(1, r - 1), PAL["dark"]["o"])
                ell(p, cx, cy - 1, max(1, r - 1), max(1, r - 2), PAL["dark"]["m"])
                for hx in (-1, 1):
                    p.put(cx + hx, cy - 1, PAL["dark"]["o"])


def t_scaffold(p, pal, d):
    """脚手架（1x5 / 1x6 细高）：双立柱 + 横杆 + 斜撑 + 踏板"""
    W, H = p.W, p.H
    oh = H - 3
    y = 2
    bw = W - 8
    x = 4
    sh(p, W // 2, H - 1, bw // 2 + 2, 2)
    for lx in (x, x + bw - 3):
        p.fill(lx, y, 3, oh, PAL["metal"]["b"])
        p.vline(lx, y, oh, PAL["metal"]["o"])
        p.vline(lx + 2, y, oh, PAL["metal"]["d"])
    step = max(14, oh // 5)
    for i in range(0, (oh - 6) // step + 1):
        yy = y + 6 + i * step
        if yy + 3 > y + oh:
            break
        p.fill(x, yy, bw, 2, PAL["metal"]["m"])
        p.hline(x, yy, bw, PAL["metal"]["l"])
        p.fill(x + 1, yy + 2, bw - 2, 3, PAL["crate"]["b"])
        p.hline(x + 1, yy + 2, bw - 2, PAL["crate"]["l"])
        p.hline(x + 1, yy + 4, bw - 2, PAL["crate"]["o"])
    for i in range(0, (oh - 6) // step):
        y0 = y + 6 + i * step
        for t in range(min(step, oh)):
            xx = x + 2 + (bw - 6) * t // max(1, step)
            p.put(xx, y0 + t, PAL["metal"]["d"])
            p.put(xx + 1, y0 + t, PAL["metal"]["o"])


def t_board(p, pal, d):
    """板类：黑板/公告栏/横幅/牌匾/招牌"""
    W, H = p.W, p.H
    st = d.get("style", "cork")
    bw = W - 8
    x = 4
    oh = min(H - 4, 26 + 10 * (p.th - 1))
    if st == "banner":
        oh = min(H - 6, 20)
    y = H - oh - 2
    sh(p, W // 2, H - 1, bw // 2, 2)

    if st == "black":
        p.fill(x, y, bw, oh, PAL["wood"]["d"])
        p.frame(x, y, bw, oh, PAL["wood"]["o"])
        ix, iy, iw, ih = x + 4, y + 4, bw - 8, oh - 10
        p.fill(ix, iy, iw, ih, PAL["dark"]["d"])
        p.fill(ix, iy, iw, 1, PAL["dark"]["b"])
        p.vline(ix, iy, ih, PAL["dark"]["b"])
        p.hline(ix + 3, iy + 4, max(4, iw // 3), PAL["white"]["m"])
        p.hline(ix + 3, iy + 7, max(3, iw // 4), PAL["white"]["d"])
        p.hline(ix + iw // 2 + 2, iy + 5, 3, PAL["white"]["d"])
        p.hline(ix + iw // 2 + 2, iy + 9, 4, PAL["white"]["d"])
        p.fill(ix + iw // 3, iy + 14, 6, 1, PAL["white"]["d"])
        p.fill(x + 4, y + oh - 5, bw - 8, 2, PAL["wood"]["m"])
        p.hline(x + 4, y + oh - 5, bw - 8, PAL["wood"]["h"])
        p.put(x + 8, y + oh - 6, PAL["white"]["paper"])
    elif st == "paper":
        p.fill(x, y, bw, oh, PAL["white"]["b"])
        p.frame(x, y, bw, oh, PAL["wood"]["d"])
        p.frame(x + 1, y + 1, bw - 2, oh - 2, PAL["wood"]["o"])
        ix, iy, iw, ih = x + 4, y + 4, bw - 8, oh - 8
        p.fill(ix, iy, iw, ih, PAL["white"]["paper"])
        p.hline(ix, iy + 3, iw, PAL["white"]["d"])
        for r in range(4):
            yy = iy + 6 + r * 5
            if yy >= iy + ih - 1:
                break
            p.hline(ix + 1, yy, iw - 2, PAL["white"]["b"])
            p.fill(ix + 2, yy - 2, max(2, iw // 3), 1, PAL["grey"]["d"])
        for c in range(1, 3):
            p.vline(ix + iw * c // 3, iy + 3, ih - 3, PAL["white"]["b"])
    elif st == "red":
        p.fill(x, y, bw, oh, PAL["red"]["b"])
        p.frame(x, y, bw, oh, PAL["wood"]["d"])
        p.frame(x + 1, y + 1, bw - 2, oh - 2, PAL["wood"]["l"])
        ix, iy, iw, ih = x + 5, y + 5, bw - 10, oh - 10
        p.fill(ix, iy, iw, ih, PAL["red"]["m"])
        p.hline(ix, iy, iw, PAL["red"]["l"])
        nh = max(2, ih // 6)
        p.fill(ix + iw // 2 - nh, iy + 2, nh * 2, 2, PAL["yellow"]["m"])
        rows = max(1, (ih - 8) // 6)
        for r in range(rows):
            yy = iy + 8 + r * 6
            if yy + 2 > iy + ih:
                break
            p.fill(ix + 2, yy, max(3, iw * 2 // 3), 1, PAL["yellow"]["l"])
            p.fill(ix + 2, yy + 2, max(2, iw // 3), 1, PAL["paper"]["l"])
    elif st == "cork":
        p.fill(x, y, bw, oh, PAL["wood"]["b"])
        p.frame(x, y, bw, oh, PAL["wood"]["o"])
        ix, iy, iw, ih = x + 3, y + 3, bw - 6, oh - 8
        p.fill(ix, iy, iw, ih, pal["b"])
        p.frame(ix, iy, iw, ih, pal["o"])
        if iw <= 9:
            # 竖长板：整列纵向排纸（宣传栏/公告板）
            ph = max(5, (ih - 2) // 4)
            for i in range(5):
                ny = iy + 1 + i * (ph + 1)
                if ny + ph > iy + ih - 1:
                    break
                p.fill(ix + 1, ny, iw - 2, ph, PAL["white"]["paper"])
                p.hline(ix + 1, ny + ph - 1, iw - 2, PAL["white"]["d"])
                p.hline(ix + 2, ny + 1, max(1, iw - 4), PAL["white"]["d"])
                p.hline(ix + 2, ny + 3, max(1, iw - 5), PAL["white"]["d"])
                if i % 2 == 0:
                    p.put(ix + 2, ny, PAL["red"]["m"])
            p.vline(ix + 1, iy + 1, ih - 2, PAL["yellow"]["m"])
        else:
            for i in range(3):
                nw = max(4, iw // 3 - 1)
                nx = ix + 1 + (i % 2) * (nw + 2)
                ny = iy + 1 + (i // 2) * max(5, ih // 2)
                if nx + nw > ix + iw - 1 or ny + 6 > iy + ih:
                    continue
                p.fill(nx, ny, nw, 6, PAL["white"]["paper"])
                p.hline(nx + 1, ny + 2, nw - 2, PAL["white"]["d"])
                p.hline(nx + 1, ny + 4, nw - 3, PAL["white"]["d"])
                p.put(nx + 1, ny, PAL["red"]["m"])
    elif st == "blue":
        p.fill(x, y, bw, oh, PAL["blue"]["b"])
        p.frame(x, y, bw, oh, PAL["blue"]["o"])
        p.hline(x + 1, y + 1, bw - 2, PAL["blue"]["l"])
        ix, iy, iw, ih = x + 4, y + 4, bw - 8, oh - 8
        p.fill(ix, iy, iw, ih, PAL["white"]["paper"])
        paper_marks(p, ix, iy, iw, ih, PAL["white"], rows=4)
        p.hline(ix + 2, iy + 1, iw - 6, PAL["red"]["b"])
    elif st == "plaque":
        p.fill(x, y, bw, oh, pal["m"])
        p.frame(x, y, bw, oh, pal["o"])
        p.frame(x + 2, y + 2, bw - 4, oh - 4, PAL["yellow"]["b"])
        for r in range(3):
            yy = y + oh // 2 - 4 + r * 4
            p.fill(x + bw // 3, yy, bw // 3, 1, PAL["yellow"]["m"])
        p.hline(x + 1, y + 1, bw - 2, pal["h"])
    elif st == "redcloth":
        p.fill(x, y + 2, bw, oh - 6, PAL["red"]["b"])
        p.hline(x, y + 2, bw, PAL["red"]["l"])
        p.hline(x, y + oh - 5, bw, PAL["red"]["o"])
        p.vline(x, y + 2, oh - 6, PAL["red"]["o"])
        p.vline(x + bw - 1, y + 2, oh - 6, PAL["red"]["o"])
        n = max(3, bw // 12)
        for i in range(n):
            cxp = x + 5 + i * (bw - 10) // max(1, n - 1) - 2
            p.fill(cxp, y + oh // 2 - 3, 4, 5, PAL["yellow"]["m"])
            p.hline(cxp, y + oh // 2 - 3, 4, PAL["yellow"]["l"])
        p.hline(x + 3, y, bw - 6, PAL["grey"]["o"])
    elif st == "hazard":
        p.fill(x, y + 2, bw, oh - 6, PAL["yellow"]["m"])
        p.frame(x, y + 2, bw, oh - 6, PAL["yellow"]["o"])
        for i in range(bw + oh):
            if i % 7 < 3:
                for t in range(3):
                    xx = x + i - t
                    yy = y + 2 + (i % max(1, oh - 6))
                    if x <= xx < x + bw:
                        p.put(xx, yy, PAL["dark"]["o"])
        p.hline(x, y + 2, bw, PAL["yellow"]["h"])
        p.fill(x, H - 4, 3, 4, PAL["dark"]["d"])
        p.fill(x + bw - 3, H - 4, 3, 4, PAL["dark"]["d"])
    elif st == "arrow":
        p.fill(x, y + 2, bw, oh - 8, PAL["blue"]["b"])
        p.frame(x, y + 2, bw, oh - 8, PAL["blue"]["o"])
        p.hline(x + 1, y + 3, bw - 2, PAL["blue"]["l"])
        cy = y + 2 + (oh - 8) // 2
        p.fill(x + 5, cy, bw - 14, 2, PAL["white"]["paper"])
        for i in range(4):
            p.fill(x + bw - 12 + i, cy - 3 + i, 2, 1, PAL["white"]["paper"])
            p.fill(x + bw - 12 + i, cy + 2 - i, 2, 1, PAL["white"]["paper"])
        p.fill(x + bw // 2 - 1, y + oh - 6, 2, 6, PAL["grey"]["d"])
    elif st == "signpost":
        p.fill(x + 5, y + 2, bw - 10, oh - 8, PAL["wood"]["b"])
        p.frame(x + 5, y + 2, bw - 10, oh - 8, PAL["wood"]["o"])
        p.hline(x + 6, y + 3, bw - 12, PAL["wood"]["l"])
        for i in range(3):
            p.fill(x + 8, y + 6 + i * 5, bw - 16 - i * 3, 1, PAL["wood"]["d"])
        for lx in (x + 6, x + bw - 9):
            p.fill(lx, y + oh - 8, 3, 8, PAL["wood"]["d"])
            p.vline(lx, y + oh - 8, 8, PAL["wood"]["o"])
    else:
        p.fill(x, y + 2, bw, oh - 10, PAL["wood"]["b"])
        p.frame(x, y + 2, bw, oh - 10, PAL["wood"]["o"])
        p.hline(x + 1, y + 3, bw - 2, PAL["wood"]["l"])
        for i in range(2):
            p.fill(x + 4, y + 6 + i * 4, bw - 8 - i * 4, 1, PAL["wood"]["d"])
        p.fill(x + bw // 2 - 1, y + oh - 8, 2, 8, PAL["wood"]["d"])


def t_stand(p, pal, d):
    """架子类：衣帽架/脸盆架/安全帽架/伞架/电钻台"""
    W, H = p.W, p.H
    v = d.get("v", "coat")
    cx = W // 2
    sh(p, cx, H - 1, max(7, W // 3), 2)
    if v == "coat":
        ph = H - 5
        top = H - 2 - ph
        p.fill(cx - 1, top, 3, ph, pal["d"])
        p.vline(cx - 1, top, ph, pal["o"])
        p.vline(cx + 1, top, ph, pal["m"])
        bw2 = max(8, W - 3)
        p.fill(cx - bw2 // 2, H - 4, bw2, 3, pal["d"])
        p.hline(cx - bw2 // 2, H - 4, bw2, pal["o"])
        p.hline(cx - bw2 // 2, H - 2, bw2, pal["o"])
        bar = max(12, W - 2)
        p.hline(cx - bar // 2, top + 1, bar, pal["o"])
        p.hline(cx - bar // 2, top, bar, pal["m"])
        cw = max(6, (W * 3) // 8)
        ch = max(7, (H * 3) // 5)
        ch = min(ch, ph - 2)
        p.fill(cx - cw - 1, top + 2, cw, ch, PAL["cloth"]["b"])
        p.hline(cx - cw - 1, top + 2, cw, PAL["cloth"]["l"])
        p.frame(cx - cw - 1, top + 2, cw, ch, PAL["cloth"]["o"])
        p.vline(cx - 1, top + 2, ch, PAL["cloth"]["o"])
        hw = max(4, W // 4)
        p.fill(cx + 2, top + 2, hw, max(4, ch // 2), PAL["grey"]["b"])
        p.hline(cx + 2, top + 2, hw, PAL["grey"]["l"])
        p.frame(cx + 2, top + 2, hw, max(4, ch // 2), PAL["grey"]["o"])
        p.fill(cx + 2, top + 3, hw, 1, PAL["dark"]["o"])
        p.fill(cx + 3, top + 2 + max(4, ch // 2), 2, max(2, ch // 3), PAL["grey"]["d"])
    elif v == "basin":
        ph = H - 12
        top = H - 2 - ph
        p.fill(cx - 1, top, 3, ph, pal["d"])
        p.vline(cx - 1, top, ph, pal["o"])
        bw3 = max(9, W - 2)
        p.fill(cx - bw3 // 2, H - 4, bw3, 3, pal["d"])
        p.hline(cx - bw3 // 2, H - 4, bw3, pal["o"])
        p.hline(cx - bw3 // 2 + 1, H - 3, bw3 - 2, pal["m"])
        p.fill(cx - bw3 // 2, top, bw3, max(5, H // 5), PAL["white"]["b"])
        p.frame(cx - bw3 // 2, top, bw3, max(5, H // 5), PAL["grey"]["o"])
        p.hline(cx - bw3 // 2 + 1, top + 1, bw3 - 2, PAL["white"]["paper"])
        p.hline(cx - bw3 // 2 + 2, top + max(5, H // 5) - 2, bw3 - 4, PAL["white"]["d"])
        p.fill(cx - max(2, W // 8), top - 3, max(4, W // 4), 3, PAL["blue"]["b"])
        p.frame(cx - max(2, W // 8), top - 3, max(4, W // 4), 3, PAL["blue"]["o"])
        p.hline(cx - max(2, W // 8) + 1, top - 3, max(2, W // 4 - 2), PAL["blue"]["l"])
    elif v == "helmet":
        y0 = H - max(8, H // 2)
        bw4 = W - 2
        p.fill(cx - bw4 // 2, y0, bw4, 2, pal["d"])
        p.hline(cx - bw4 // 2, y0, bw4, pal["o"])
        p.hline(cx - bw4 // 2, y0 + 1, bw4, pal["m"])
        for lx in (cx - bw4 // 2, cx + bw4 // 2 - 2):
            p.fill(lx, y0 + 2, 2, H - 3 - y0, pal["d"])
            p.vline(lx, y0 + 2, H - 3 - y0, pal["o"])
        for i in range(2):
            hcx = cx - bw4 // 4 + i * (bw4 // 2)
            hr = max(3, bw4 // 6)
            hy = y0 - max(3, H // 10)
            ell(p, hcx, hy, hr, max(2, H // 12), PAL["yellow"]["o"])
            ell(p, hcx, hy, hr - 1, max(1, H // 14), PAL["yellow"]["m"])
            p.hline(hcx - hr, hy, hr * 2, PAL["yellow"]["b"])
            p.hline(hcx - hr - 1, hy + 1, hr * 2 + 2, PAL["yellow"]["l"])
            p.put(hcx, hy - 1, PAL["yellow"]["h"])
        p.fill(cx - bw4 // 2, y0 + 2, 2, H - 3 - y0, pal["o"])
        y1 = y0 + max(6, H // 3)
        if y1 + 3 < H - 2:
            p.fill(cx - bw4 // 2, y1, bw4, 2, pal["d"])
            p.hline(cx - bw4 // 2, y1, bw4, pal["o"])
            p.hline(cx - bw4 // 2, y1 + 1, bw4, pal["m"])
            for i in range(2):
                bx = cx - bw4 // 4 + i * (bw4 // 2) - 2
                bhh = max(3, H // 14)
                p.fill(bx, y1 - bhh, max(4, bw4 // 4), bhh, PAL["grey"]["b"])
                p.frame(bx, y1 - bhh, max(4, bw4 // 4), bhh, PAL["grey"]["o"])
                p.hline(bx + 1, y1 - bhh, max(2, bw4 // 4 - 2), PAL["grey"]["l"])
    elif v == "umbrella":
        bw = W - 2
        bh = max(8, H // 2)
        x0 = cx - bw // 2
        p.fill(x0, H - bh - 2, bw, bh, PAL["metal"]["b"])
        p.hline(x0, H - bh - 2, bw, PAL["metal"]["l"])
        p.frame(x0, H - bh - 2, bw, bh, PAL["metal"]["o"])
        p.hline(x0 + 1, H - bh - 2, bw - 2, PAL["metal"]["m"])
        p.hline(x0 + 1, H - 3, bw - 2, PAL["metal"]["d"])
        um = max(6, H // 3)
        for i, dx in enumerate((-bw // 4, 0, bw // 4)):
            p.fill(cx + dx, H - bh - 2 - um + i, 1, um, PAL["wood"]["d"])
            p.fill(cx + dx + 1, H - bh - 2 - um + i, 1, um, PAL["wood"]["o"])
            p.fill(cx + dx - 1, H - bh - 3 - um + i, 3, 2, PAL["red"]["b"])
            p.put(cx + dx, H - bh - 4 - um + i, PAL["red"]["o"])
    elif v == "drill":
        bw = W - 2
        x = 1
        oh = max(14, (H * 3) // 4)
        y = H - oh
        p.fill(x, y, bw, 5, PAL["crate"]["m"])
        p.hline(x, y, bw, PAL["crate"]["l"])
        p.frame(x, y, bw, 5, PAL["crate"]["o"])
        for lx in (x, x + bw - 3):
            p.fill(lx, y + 5, 3, oh - 5, PAL["crate"]["d"])
            p.vline(lx, y + 5, oh - 5, PAL["crate"]["o"])
        p.fill(x + 1, y - 4, bw - 2, 3, PAL["metal"]["b"])
        p.frame(x + 1, y - 4, bw - 2, 3, PAL["metal"]["o"])
        p.hline(x + 2, y - 4, bw - 4, PAL["metal"]["l"])
        p.fill(cx - 2, y - max(8, H // 3), 5, max(5, H // 3), PAL["metal"]["b"])
        p.frame(cx - 2, y - max(8, H // 3), 5, max(5, H // 3), PAL["metal"]["o"])
        p.fill(cx - 1, y - max(8, H // 3) + 2, 3, max(3, H // 4), PAL["metal"]["l"])


def t_lamp(p, pal, d):
    """灯：台灯 / 煤油灯"""
    W, H = p.W, p.H
    v = d.get("v", "desk")
    cx = W // 2
    if v == "desk":
        base = W - 2
        p.fill(cx - base // 2, H - 3, base, 3, PAL["metal"]["d"])
        p.frame(cx - base // 2, H - 3, base, 3, PAL["metal"]["o"])
        p.hline(cx - base // 2 + 1, H - 3, base - 2, PAL["metal"]["m"])
        ph = max(5, H // 5)
        p.fill(cx - 1, H - 3 - ph, 2, ph, PAL["metal"]["b"])
        p.vline(cx - 1, H - 3 - ph, ph, PAL["metal"]["m"])
        sh_w = W
        sh_h = max(6, (H * 2) // 5)
        sy = H - 4 - ph - sh_h
        for i in range(sh_h):
            ww = sh_w - (sh_h - 1 - i) * 2
            if ww < 4:
                ww = 4
            p.fill(cx - ww // 2, sy + i, ww, 1,
                   PAL["yellow"]["m"] if i < sh_h - 1 else PAL["yellow"]["b"])
        for i in range(1, sh_h, 2):
            p.hline(cx - (sh_w - (sh_h - 1 - i) * 2) // 2 + 1, sy + i,
                    (sh_w - (sh_h - 1 - i) * 2) - 2, PAL["yellow"]["h"])
        p.hline(cx - sh_w // 2, sy, sh_w, PAL["yellow"]["o"])
        p.hline(cx - sh_w // 2, sy + sh_h - 1, sh_w - 2 * (sh_h - 1), PAL["yellow"]["o"])
        p.hline(cx - sh_w // 4, sy + sh_h, max(3, sh_w // 2), PAL["yellow"]["l"])
        sh(p, cx, H - 1, max(7, W // 3), 2)
    else:
        bw = W - 2
        bh = max(6, H // 3)
        cx0 = cx - bw // 2
        p.fill(cx0, H - bh - 2, bw, bh, PAL["metal"]["b"])
        p.frame(cx0, H - bh - 2, bw, bh, PAL["metal"]["o"])
        p.hline(cx0 + 1, H - bh - 1, bw - 2, PAL["metal"]["l"])
        p.hline(cx0 + 2, H - 3, bw - 4, PAL["metal"]["d"])
        gh = max(8, (H * 2) // 5)
        gw = max(7, bw // 2)
        p.fill(cx - gw // 2, H - bh - 2 - gh, gw, gh, PAL["yellow"]["l"])
        p.vline(cx - gw // 2, H - bh - 2 - gh, gh, PAL["yellow"]["m"])
        p.vline(cx + gw // 2 - 1, H - bh - 2 - gh, gh, PAL["yellow"]["b"])
        p.hline(cx - gw // 2, H - bh - 3 - gh, gw, PAL["yellow"]["o"])
        p.hline(cx - gw // 2 + 1, H - bh - 4 - gh, gw - 2, PAL["yellow"]["m"])
        p.fill(cx - 1, H - bh - 2 - gh + 2, 3, max(3, gh // 2), PAL["yellow"]["h"])
        p.hline(cx - gw // 2 - 1, H - bh - 4 - gh - 1, gw + 2, PAL["metal"]["o"])
        p.put(cx, H - bh - 5 - gh, PAL["metal"]["o"])
        sh(p, cx, H - 1, max(7, W // 3), 2)


def t_abacus(p, pal, d):
    """算盘（1x1）：木框 + 档杆 + 算珠"""
    W, H = p.W, p.H
    bw, oh = 26, 22
    x = (W - bw) // 2
    y = H - oh - 8
    sh(p, W // 2, H - 1, 10, 2)
    p.fill(x, y, bw, oh, PAL["wood"]["b"])
    p.frame(x, y, bw, oh, PAL["wood"]["o"])
    p.frame(x + 2, y + 2, bw - 4, oh - 4, PAL["wood"]["d"])
    p.fill(x + 2, y + 8, bw - 4, 2, PAL["wood"]["m"])
    p.hline(x + 2, y + 8, bw - 4, PAL["wood"]["l"])
    for i in range(1, bw - 4, 4):
        xx = x + 3 + i
        if xx > x + bw - 5:
            break
        p.vline(xx, y + 3, oh - 6, PAL["wood"]["o"])
        p.fill(xx - 1, y + 4, 3, 2, PAL["dark"]["d"])
        c = PAL["red"]["b"] if (i // 4) % 2 == 0 else PAL["red"]["m"]
        p.fill(xx - 1, y + 11, 3, 2, c)
        p.fill(xx - 1, y + 14, 3, 2, c)
        p.put(xx - 1, y + 11, PAL["red"]["l"])


def t_clock(p, pal, d):
    """旧挂钟"""
    W, H = p.W, p.H
    cx = W // 2
    cy = H - 34
    sh(p, cx, H - 1, 8, 2)
    p.fill(cx - 2, cy + 10, 4, 12, PAL["wood"]["d"])
    p.vline(cx - 2, cy + 10, 12, PAL["wood"]["o"])
    p.vline(cx + 1, cy + 10, 12, PAL["wood"]["o"])
    disc(p, cx, cy, 10, PAL["wood"], 10)
    disc(p, cx, cy, 7, PAL["paper"], 7)
    p.vline(cx, cy - 4, 5, PAL["dark"]["o"])
    p.hline(cx, cy, 4, PAL["dark"]["o"])
    for a in range(12):
        ang = a * math.pi / 6
        p.put(cx + round(6 * math.sin(ang)), cy - round(6 * math.cos(ang)), PAL["wood"]["d"])


def t_books(p, pal, d):
    """账本堆"""
    W, H = p.W, p.H
    sh(p, W // 2, H - 1, 12, 2)
    tiers = [(26, 5, 6), (24, 4, 11), (22, 4, 15), (18, 4, 19), (14, 4, 23)]
    for bw, bh, dy in tiers:
        x = (W - bw) // 2 + (dy % 3) - 1
        y = H - dy - bh
        c = PAL["paper"] if (dy // 4) % 2 else PAL["cloth"]
        p.fill(x, y, bw, bh, c["b"])
        p.hline(x, y, bw, c["l"])
        p.hline(x, y + bh - 1, bw, c["o"])
        p.vline(x, y, bh, c["o"])
        p.vline(x + bw - 1, y, bh, c["o"])
        p.fill(x + 2, y + 1, bw - 6, 1, PAL["white"]["paper"])
        p.fill(x + bw - 5, y + 2, 2, 2, PAL["red"]["b"])


def t_quilt(p, pal, d):
    """被褥：叠好的两摞"""
    W, H = p.W, p.H
    bw = W - 8
    x = 4
    oh = 16
    y = H - oh - 2
    sh(p, W // 2, H - 1, bw // 2, 2)
    for i in range(3):
        yy = y + i * 5
        p.fill(x + i, yy, bw - i * 2, 5, PAL["cloth"]["m"] if i % 2 == 0 else PAL["cloth"]["b"])
        p.hline(x + i, yy, bw - i * 2, PAL["cloth"]["l"])
        p.hline(x + i, yy + 4, bw - i * 2, PAL["cloth"]["o"])
    p.vline(x, y, oh - 3, PAL["cloth"]["o"])
    p.vline(x + bw - 1, y, oh - 3, PAL["cloth"]["o"])
    p.fill(x + 3, y - 5, 12, 5, PAL["paper"]["l"])
    p.hline(x + 3, y - 5, 12, PAL["paper"]["paper"])
    p.frame(x + 3, y - 5, 12, 5, PAL["paper"]["d"])


def t_bed(p, pal, d):
    """床：床头板 + 床垫 + 被子条纹 + 枕头 + 床脚（按 H 比例，3x3 也够密）"""
    W, H = p.W, p.H
    bw = W - 6
    x = 3
    oh = min(H - 8, max(22, (H * 68) // 100))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    # 床头板（左侧竖板，顶到床垫上沿）
    p.fill(x, y - 6, 5, oh + 4, PAL["wood"]["d"])
    p.frame(x, y - 6, 5, oh + 4, PAL["wood"]["o"])
    p.hline(x + 1, y - 4, 3, PAL["wood"]["m"])
    # 床体（被子/床垫）：占满剩余宽度与高度
    bx = x + 5
    bh = oh - 3
    p.fill(bx, y, bw - 5, bh, PAL["cloth"]["b"])
    p.frame(bx, y, bw - 5, bh, PAL["cloth"]["o"])
    # 被子横向条纹（3 档平色，等分高度）
    rows = max(3, bh // 5)
    step = max(1, bh // rows)
    for i in range(rows):
        yy = y + 1 + i * step
        if yy + step > y + bh - 1:
            break
        c = PAL["cloth"]["m"] if i % 2 == 0 else PAL["cloth"]["l"]
        p.fill(bx + 1, yy, bw - 7, step - 1, c)
        p.hline(bx + 1, yy, bw - 7, PAL["cloth"]["h"] if i % 2 == 0 else PAL["cloth"]["m"])
    # 枕头（靠床头一侧，压在被子上）
    pw = max(8, (bw - 8) // 3)
    ph = max(5, bh // 5)
    p.fill(bx + 1, y + 1, pw, ph, PAL["paper"]["paper"])
    p.hline(bx + 1, y + 1, pw, PAL["paper"]["l"])
    p.frame(bx + 1, y + 1, pw, ph, PAL["paper"]["d"])
    # 床脚
    p.fill(x + 1, H - 4, 3, 4, PAL["wood"]["d"])
    p.fill(x + bw - 4, H - 4, 3, 4, PAL["wood"]["d"])

def t_sofa(p, pal, d):
    W, H = p.W, p.H
    bw = W - 6
    x = 3
    oh = 24
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    p.fill(x, y, bw, 12, PAL["cloth"]["b"])
    p.hline(x + 1, y, bw - 2, PAL["cloth"]["l"])
    p.frame(x, y, bw, 12, PAL["cloth"]["o"])
    p.fill(x + 2, y + 12, bw - 4, 6, PAL["cloth"]["m"])
    p.hline(x + 2, y + 12, bw - 4, PAL["cloth"]["h"])
    p.frame(x + 2, y + 12, bw - 4, 6, PAL["cloth"]["o"])
    for ax in (x, x + bw - 4):
        p.fill(ax, y + 8, 4, 12, PAL["cloth"]["d"])
        p.frame(ax, y + 8, 4, 12, PAL["cloth"]["o"])
        p.hline(ax + 1, y + 8, 2, PAL["cloth"]["m"])
    for lx in (x + 4, x + bw - 7):
        p.fill(lx, y + 20, 3, 4, PAL["wood"]["d"])


def t_stage(p, pal, d):
    """台（升旗台/主席台）：台面 + 台身 + 两级台阶"""
    W, H = p.W, p.H
    bw = W - 4
    x = 2
    oh = max(14, min(H - 2, int(H * 0.72)))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    top = max(3, oh // 5)
    p.fill(x, y, bw, oh, pal["b"])
    p.frame(x, y, bw, oh, pal["o"])
    p.hline(x + 1, y + 1, bw - 2, pal["h"])
    p.fill(x, y, bw, top, pal["m"])
    p.hline(x + 1, y, bw - 2, pal["l"])
    p.hline(x, y + top - 1, bw, pal["b"])
    if d.get("carpet"):
        p.fill(x + 2, y + 1, bw - 4, max(1, top - 2), PAL["red"]["b"])
        p.hline(x + 2, y + 1, bw - 4, PAL["red"]["m"])
        p.frame(x + 2, y + 1, bw - 4, max(1, top - 2), PAL["red"]["o"])
        cy = y + top
        chh = oh - top - 1
        if chh > 2:
            p.fill(x + 1, cy, bw - 2, chh, PAL["red"]["b"])
            for i in range(3, bw - 3, 3):
                p.vline(x + i, cy, chh, PAL["red"]["o"])
                p.vline(x + i + 1, cy, chh, PAL["red"]["m"])
            p.hline(x + 1, cy, bw - 2, PAL["yellow"]["m"])
            p.hline(x + 1, cy + 1, bw - 2, PAL["red"]["d"])
            p.hline(x + 1, y + oh - 2, bw - 2, PAL["red"]["o"])
    # 台阶（两级，宽度递减）
    for i in range(2):
        sy = y + oh - 1 - i * 2
        if sy <= y + top:
            break
        p.fill(x + 3 + i * 3, sy - 1, bw - 6 - i * 6, 1, pal["d"])
    p.hline(x + 2, y + oh - 1, bw - 4, pal["o"])


def t_stairs(p, pal, d):
    """楼梯 2x3"""
    W, H = p.W, p.H
    bw = W - 6
    x = 3
    n = 6
    sh(p, W // 2, H - 1, bw // 2, 2)
    for i in range(n):
        sh_y = H - 6 - i * 7
        sh_h = 7
        p.fill(x, sh_y, bw, sh_h, pal["b"])
        p.hline(x, sh_y, bw, pal["l"])
        p.hline(x, sh_y + sh_h - 1, bw, pal["o"])
        p.vline(x, sh_y, sh_h, pal["o"])
        p.vline(x + bw - 1, sh_y, sh_h, pal["o"])
        p.fill(x + 1, sh_y + sh_h - 3, bw - 2, 2, pal["d"])
    for i in range(n):
        sh_y = H - 6 - i * 7
        p.fill(x + 2, sh_y - 6, 2, 6, pal["d"])


def t_tree(p, pal, d):
    W, H = p.W, p.H
    cx = W // 2
    sh(p, cx, H - 1, 10, 2)
    p.fill(cx - 2, H - 20, 5, 20, PAL["wood"]["d"])
    p.vline(cx - 2, H - 20, 20, PAL["wood"]["o"])
    p.vline(cx + 2, H - 20, 20, PAL["wood"]["o"])
    p.vline(cx, H - 20, 20, PAL["wood"]["m"])
    r = min(12, W // 2 - 2)
    cy = H - 26
    ell(p, cx, cy, r + 1, r, PAL["green"]["o"])
    ell(p, cx, cy, r, r - 1, PAL["green"]["b"])
    ell(p, cx - 3, cy - 3, r - 5, r - 6, PAL["green"]["m"])
    ell(p, cx - 5, cy - 5, r - 8, r - 9, PAL["green"]["l"])
    for dx, dy in ((-4, 2), (3, -1), (1, 4)):
        p.put(cx + dx, cy + dy, PAL["red"]["m"])


def t_flowerbed(p, pal, d):
    W, H = p.W, p.H
    bw = W - 6
    x = 3
    oh = 14
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    p.fill(x, y, bw, oh, PAL["stone"]["b"])
    p.hline(x, y, bw, PAL["stone"]["l"])
    p.frame(x, y, bw, oh, PAL["stone"]["o"])
    for i in range(1, oh // 4):
        p.hline(x + 1, y + i * 4, bw - 2, PAL["stone"]["d"])
    p.fill(x + 2, y + 2, bw - 4, 4, PAL["wood"]["d"])
    for i in range(0, bw - 6, 4):
        fx = x + 3 + i
        p.fill(fx, y - 4, 1, 4, PAL["green"]["b"])
        p.put(fx, y - 5, PAL["red"]["m"] if i % 8 else PAL["yellow"]["m"])
        p.put(fx + 1, y - 5, PAL["red"]["l"] if i % 8 else PAL["yellow"]["l"])


def t_mailbox(p, pal, d):
    W, H = p.W, p.H
    cx = W // 2
    sh(p, cx, H - 1, 8, 2)
    p.fill(cx - 1, H - 22, 3, 22, PAL["metal"]["d"])
    p.vline(cx - 1, H - 22, 22, PAL["metal"]["o"])
    bw, bh = 18, 12
    x = cx - bw // 2
    y = H - 34
    p.fill(x, y, bw, bh, PAL["blue"]["b"])
    p.hline(x + 1, y, bw - 2, PAL["blue"]["l"])
    p.frame(x, y, bw, bh, PAL["blue"]["o"])
    p.fill(x + 2, y + 2, bw - 4, 2, PAL["dark"]["o"])
    p.hline(x + 3, y + 7, bw - 6, PAL["blue"]["h"])


def t_broom(p, pal, d):
    W, H = p.W, p.H
    cx = W // 2
    sh(p, cx, H - 1, 8, 2)
    p.fill(cx + 3, H - 34, 2, 20, PAL["wood"]["m"])
    p.vline(cx + 3, H - 34, 20, PAL["wood"]["o"])
    for i in range(12):
        p.fill(cx - 8 + i, H - 15 + i // 4, 2, 15 - i // 4,
               PAL["yellow"]["m"] if i % 2 else PAL["yellow"]["b"])
    p.fill(cx - 8, H - 16, 18, 3, PAL["red"]["b"])
    p.hline(cx - 8, H - 16, 18, PAL["red"]["l"])
    p.frame(cx - 8, H - 16, 18, 3, PAL["red"]["o"])


def t_mop(p, pal, d):
    W, H = p.W, p.H
    cx = W // 2
    sh(p, cx, H - 1, 9, 2)
    p.fill(cx + 2, H - 36, 2, 24, PAL["wood"]["m"])
    p.vline(cx + 2, H - 36, 24, PAL["wood"]["o"])
    p.fill(cx - 2, H - 13, 10, 3, PAL["grey"]["b"])
    p.frame(cx - 2, H - 13, 10, 3, PAL["grey"]["o"])
    for i in range(8):
        p.fill(cx - 5 + i * 2, H - 11, 2, 8 + (i % 3), PAL["white"]["b"])
        p.put(cx - 5 + i * 2, H - 11, PAL["white"]["d"])


def t_rocking(p, pal, d):
    """摇摇马"""
    W, H = p.W, p.H
    cx = W // 2
    bw = W - 4
    sh(p, cx, H - 1, bw // 2, 2)
    # 摇杆
    ry = H - 3
    half = max(6, bw // 2)
    for i in range(-half, half + 1):
        yy = ry - abs(i) // 4
        p.put(cx + i, yy, PAL["wood"]["o"])
        p.put(cx + i, yy - 1, PAL["wood"]["b"])
    leg = max(4, H // 5)
    bodyh = max(5, H // 6)
    bodyy = ry - leg - bodyh
    # 四条腿
    for dx in (-bw // 5, -bw // 5 + 3, bw // 5 - 3, bw // 5):
        p.fill(cx + dx, bodyy + bodyh, 2, leg, PAL["wood"]["m"])
        p.vline(cx + dx, bodyy + bodyh, leg, PAL["wood"]["o"])
    # 身体
    bx0 = cx - bw // 3
    bwid = bw // 2 + 1
    p.fill(bx0, bodyy, bwid, bodyh, PAL["paper"]["b"])
    p.hline(bx0, bodyy, bwid, PAL["paper"]["l"])
    p.frame(bx0, bodyy, bwid, bodyh, PAL["paper"]["o"])
    # 脖子 + 头
    neck = max(3, H // 8)
    nx = cx + bw // 6
    p.fill(nx, bodyy - neck, 3, neck + 1, PAL["paper"]["b"])
    p.frame(nx, bodyy - neck, 3, neck + 1, PAL["paper"]["o"])
    hw = max(4, bw // 4)
    hy = bodyy - neck - 3
    p.fill(nx, hy, hw, 4, PAL["paper"]["b"])
    p.frame(nx, hy, hw, 4, PAL["paper"]["o"])
    p.put(nx + hw - 1, hy + 1, PAL["dark"]["o"])
    # 鬃毛 / 尾巴 / 鞍
    p.fill(nx - 1, bodyy - neck + 1, 2, max(2, neck - 1), PAL["red"]["m"])
    p.fill(bx0 - 2, bodyy + 1, 2, max(3, bodyh - 1), PAL["red"]["m"])
    p.fill(bx0 + 1, bodyy - 1, max(3, bwid // 2), 1, PAL["red"]["b"])


def t_cart(p, pal, d):
    """板车（平车）/ 手推车（带斗）"""
    W, H = p.W, p.H
    bw = W - 4
    x = 2
    sh(p, W // 2, H - 1, bw // 2, 2)
    wheel_r = max(3, H // 5)
    bedh = max(3, H // 6)
    by = H - wheel_r * 2 - bedh + 2
    p.fill(x, by, bw, bedh, pal["b"])
    p.hline(x, by, bw, pal["l"])
    p.hline(x, by + bedh - 1, bw, pal["o"])
    p.frame(x, by, bw, bedh, pal["o"])
    rail = max(2, H // 8)
    for rx in (x, x + bw - 3):
        p.fill(rx, by - rail, 3, rail, pal["m"])
        p.vline(rx, by - rail, rail, pal["o"])
        p.vline(rx + 2, by - rail, rail, pal["o"])
    p.fill(x + 3, by - rail, bw - 6, 1, pal["d"])
    p.fill(x + bw, by + 1, 2, max(2, bedh), pal["d"])
    p.vline(x + bw + 1, by + 1, max(2, bedh), pal["o"])
    for wx in (x + bw // 4, x + bw // 2 + bw // 5):
        disc(p, wx, H - wheel_r, wheel_r, PAL["wood"], wheel_r)
        p.put(wx, H - wheel_r, PAL["metal"]["m"])
        for a in range(wheel_r // 2):
            p.put(wx - a, H - wheel_r - a, PAL["wood"]["d"])
            p.put(wx + a, H - wheel_r + a, PAL["wood"]["d"])
    if d.get("hopper"):
        hh = max(5, H // 4)
        p.fill(x + 1, by - rail - hh, bw - 4, hh, PAL["grey"]["b"])
        p.frame(x + 1, by - rail - hh, bw - 4, hh, PAL["grey"]["o"])
        p.hline(x + 2, by - rail - hh, bw - 6, PAL["grey"]["l"])
        p.fill(x + 3, by - rail - hh + 2, bw - 8, hh - 4, PAL["stone"]["m"])
    else:
        lh = max(4, H // 5)
        p.fill(x + 2, by - lh, bw - 8, lh, PAL["sand"]["b"])
        p.hline(x + 2, by - lh, bw - 8, PAL["sand"]["l"])
        p.frame(x + 2, by - lh, bw - 8, lh, PAL["sand"]["o"])
        for i in range(3):
            box(p, x + 3 + i * max(5, (bw - 10) // 3), by - lh - 3, 5, 4, PAL["crate"], brace=False)


def t_tub(p, pal, d):
    """水缸 / 酒坛（陶缸）：口沿椭圆 + 鼓腹缸身 + 底部投影"""
    W, H = p.W, p.H
    cx = W // 2
    bw = W - 2
    if bw < 8:
        bw = 8
    oh = min(H - 4, max(14, int(H * 0.62)))
    y = H - oh - 2
    sh(p, cx, H - 1, bw // 2, 2)
    knee = int(oh * 0.42)
    for i in range(oh):
        if i < knee:
            ww = 0.80 + 0.20 * (i / max(1, knee))
        else:
            t = (i - knee) / max(1, oh - 1 - knee)
            ww = 1.00 - 0.40 * t
        w = int(bw * ww)
        if w < 4:
            w = 4
        x0 = cx - w // 2
        c = PAL["stone"]["b"] if i < knee else PAL["stone"]["d"]
        p.fill(x0, y + i, w, 1, c)
        # 左右暗边
        p.put(x0, y + i, PAL["stone"]["o"])
        p.put(x0 + w - 1, y + i, PAL["stone"]["o"])
        # 左上高光
        if 2 < i < oh - 3:
            p.put(x0 + 1, y + i, PAL["stone"]["l"])
    # 口沿
    ell(p, cx, y, bw // 2, 3, PAL["stone"]["o"])
    ell(p, cx, y + 1, max(2, bw // 2 - 1), 2, PAL["stone"]["m"])
    ell(p, cx, y + 2, max(1, bw // 2 - 3), 1, PAL["stone"]["d"])
    p.hline(cx - bw // 2, y, bw, PAL["stone"]["o"])
    # 中腰束带
    band = y + int(oh * 0.62)
    half = int(bw * 0.42)
    p.hline(cx - half, band, half * 2, PAL["stone"]["o"])
    p.hline(cx - half, band + 1, half * 2, PAL["stone"]["m"])
    # 底足
    p.hline(cx - int(bw * 0.30), y + oh - 2, int(bw * 0.60), PAL["stone"]["o"])
    for lx in (cx - int(bw * 0.30), cx + int(bw * 0.30) - 2):
        p.fill(lx, y + oh - 1, 2, 2, PAL["stone"]["d"])
        p.vline(lx, y + oh - 1, 2, PAL["stone"]["o"])


def t_toilet(p, pal, d):
    """蹲便器（地面蹲坑）/ 坐便器"""
    W, H = p.W, p.H
    v = d.get("v", "squat")
    if v == "squat":
        bw = max(10, W - 4)
        x = (W - bw) // 2
        dh = max(9, H // 2)
        y = H - dh - 1
        sh(p, W // 2, H - 1, bw // 2, 2)
        p.fill(x, y, bw, dh, PAL["white"]["b"])
        p.frame(x, y, bw, dh, PAL["grey"]["o"])
        p.hline(x + 1, y + 1, bw - 2, PAL["white"]["paper"])
        p.hline(x + 1, y + dh - 2, bw - 2, PAL["white"]["d"])
        sw = max(5, bw // 3)
        p.fill(W // 2 - sw // 2, y + dh // 3, sw, max(4, dh // 3), PAL["dark"]["b"])
        p.frame(W // 2 - sw // 2, y + dh // 3, sw, max(4, dh // 3), PAL["dark"]["o"])
        for fx in (x - 2, x + bw):
            p.fill(fx, y + 2, 2, max(3, dh // 2), PAL["grey"]["m"])
            p.frame(fx, y + 2, 2, max(3, dh // 2), PAL["grey"]["o"])
        th_ = max(3, H // 8)
        p.fill(W // 2 - bw // 3, y - th_, max(7, bw // 2), th_, PAL["white"]["m"])
        p.frame(W // 2 - bw // 3, y - th_, max(7, bw // 2), th_, PAL["grey"]["o"])
        p.hline(W // 2 - bw // 3 + 1, y - th_, max(5, bw // 2 - 2), PAL["white"]["paper"])
    else:
        bw = W - 2
        x = (W - bw) // 2
        th_ = max(5, H // 4)
        p.fill(x, H - th_ - 3, bw, th_, PAL["white"]["b"])
        p.frame(x, H - th_ - 3, bw, th_, PAL["grey"]["o"])
        p.hline(x + 1, H - th_ - 3, bw - 2, PAL["white"]["paper"])
        p.fill(W // 2 - 1, H - th_ - 3, 2, th_, PAL["grey"]["m"])
        p.fill(x + 2, H - th_ - 4, bw - 4, 1, PAL["white"]["m"])
        bw2 = max(10, W - 4)
        ell(p, W // 2, H - 4, bw2 // 2, max(3, H // 8), PAL["white"]["b"])
        ell(p, W // 2, H - 4, bw2 // 2 - 2, max(2, H // 10), PAL["white"]["m"])
        ell(p, W // 2, H - 4, max(3, bw2 // 6), max(2, H // 16), PAL["grey"]["m"])
        ell(p, W // 2, H - 4, max(2, bw2 // 10), max(1, H // 24), PAL["dark"]["b"])
        p.hline(x + 1, H - th_ - 3, bw - 2, PAL["white"]["paper"])
        sh(p, W // 2, H - 1, bw2 // 2, 2)


def t_shower(p, pal, d):
    """淋浴（1x1 / 1x3）：瓷砖背板 + 花洒"""
    W, H = p.W, p.H
    bw = W - 8
    x = 4
    oh = min(H - 4, 30 + 20 * (p.th - 1))
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    p.fill(x, y, bw, oh, PAL["white"]["b"])
    for i in range(0, oh, 6):
        p.hline(x, y + i, bw, PAL["white"]["d"])
    for i in range(0, bw, 6):
        p.vline(x + i, y, oh, PAL["white"]["d"])
    p.frame(x, y, bw, oh, PAL["grey"]["o"])
    p.fill(x + bw // 2, y, 2, oh // 3, PAL["metal"]["m"])
    p.fill(x + bw // 2 - 4, y + oh // 3, 10, 3, PAL["metal"]["b"])
    p.frame(x + bw // 2 - 4, y + oh // 3, 10, 3, PAL["metal"]["o"])
    for dy in range(oh // 3 + 5, oh - 4, 5):
        p.put(x + bw // 2 - 2, y + dy, PAL["blue"]["h"])
        p.put(x + bw // 2 + 3, y + dy + 2, PAL["blue"]["h"])
    p.fill(x + bw // 2 - 3, H - 4, 7, 3, PAL["grey"]["m"])
    p.hline(x + bw // 2 - 3, H - 4, 7, PAL["grey"]["o"])


def t_shed(p, pal, d):
    """水泥库：小棚屋"""
    W, H = p.W, p.H
    bw = W - 8
    x = 4
    oh = min(H - 4, 34)
    y = H - oh
    sh(p, W // 2, H - 1, bw // 2, 2)
    p.fill(x, y + 12, bw, oh - 12, PAL["stone"]["b"])
    p.frame(x, y + 12, bw, oh - 12, PAL["stone"]["o"])
    for i in range(12, oh, 6):
        p.hline(x + 1, y + i, bw - 2, PAL["stone"]["d"])
    roof_h = 14
    for i in range(roof_h):
        ww = bw - i * (bw // roof_h)
        if ww <= 0:
            break
        p.fill(x + (bw - ww) // 2, y + i, ww, 1,
               PAL["metal"]["b"] if i < roof_h - 3 else PAL["metal"]["d"])
    p.hline(x, y + roof_h - 1, bw, PAL["metal"]["o"])
    for t in range(bw):
        if t % 5 == 0:
            p.put(x + t, y + roof_h - 1, PAL["metal"]["m"])
    p.fill(x + bw // 2 - 6, y + 20, 12, oh - 20, PAL["dark"]["d"])
    p.fill(x + bw // 2 - 6, y + 20, 12, 2, PAL["dark"]["o"])
    p.fill(x + 2, y + oh - 8, 8, 7, PAL["bag"]["b"])
    p.frame(x + 2, y + oh - 8, 8, 7, PAL["bag"]["o"])


def t_millstone(p, pal, d):
    """上磨盘（立着的圆盘）"""
    W, H = p.W, p.H
    cx = W // 2
    r = 12
    cy = H - r - 6
    sh(p, cx, H - 1, 10, 2)
    ell(p, cx, cy, r + 1, r + 1, PAL["stone"]["o"])
    ell(p, cx, cy, r, r, PAL["stone"]["b"])
    ell(p, cx - 2, cy - 2, r - 4, r - 4, PAL["stone"]["m"])
    ell(p, cx, cy, 2, 2, PAL["stone"]["d"])
    for a in range(8):
        ang = a * math.pi / 4
        for rr in range(4, r - 2):
            p.put(cx + rr * math.cos(ang), cy + rr * math.sin(ang), PAL["stone"]["d"])
    p.fill(cx - r - 2, H - 6, 3, 6, PAL["wood"]["d"])
    p.fill(cx + r - 1, H - 6, 3, 6, PAL["wood"]["d"])


def t_thermos(p, pal, d):
    W, H = p.W, p.H
    cx = W // 2
    sh(p, cx, H - 1, 8, 2)
    bw, bh = 12, 24
    x = cx - bw // 2
    y = H - bh - 2
    p.fill(x, y, bw, bh, PAL["red"]["b"])
    p.vline(x + 1, y, bh, PAL["red"]["l"])
    p.vline(x + bw - 2, y, bh, PAL["red"]["d"])
    p.frame(x, y, bw, bh, PAL["red"]["o"])
    p.fill(x, y, bw, 4, PAL["metal"]["m"])
    p.frame(x, y, bw, 4, PAL["metal"]["o"])
    p.hline(x + 1, y, bw - 2, PAL["metal"]["h"])
    p.hline(x + 2, y + 10, bw - 4, PAL["paper"]["l"])
    p.hline(x + 2, y + 13, bw - 6, PAL["paper"]["l"])
    p.fill(x - 3, y + 5, 3, 6, PAL["metal"]["o"])


def t_flagpole(p, pal, d):
    """旗杆：底座 + 杆 + 旗"""
    W, H = p.W, p.H
    cx = W // 2
    base_h = max(3, H // 8)
    base_w = W - 2
    sh(p, cx, H - 1, base_w // 2, 2)
    p.fill(cx - base_w // 2, H - base_h - 1, base_w, base_h, PAL["stone"]["b"])
    p.hline(cx - base_w // 2, H - base_h - 1, base_w, PAL["stone"]["l"])
    p.hline(cx - base_w // 2, H - 2, base_w, PAL["stone"]["d"])
    p.frame(cx - base_w // 2, H - base_h - 1, base_w, base_h, PAL["stone"]["o"])
    ph = H - base_h - 3
    py = H - base_h - 1 - ph
    p.fill(cx - 1, py, 2, ph, PAL["metal"]["l"])
    p.vline(cx, py, ph, PAL["metal"]["d"])
    p.vline(cx - 2, py, ph, PAL["metal"]["o"])
    p.put(cx - 1, py, PAL["yellow"]["m"])
    fh = max(5, H // 3)
    fw = max(7, W // 2)
    p.fill(cx + 1, py + 1, fw, fh, PAL["red"]["b"])
    p.hline(cx + 1, py + 1, fw, PAL["red"]["l"])
    p.hline(cx + 1, py + fh, fw, PAL["red"]["o"])
    p.vline(cx + fw, py + 1, fh, PAL["red"]["o"])
    p.vline(cx + fw + 1, py + 1, fh, PAL["red"]["o"])
    for i in range(3):
        p.put(cx + 3 + i * 3, py + 2 + (i % 2), PAL["yellow"]["m"])
    p.fill(cx + 2 + fw // 3, py + fh // 2, 2, 2, PAL["yellow"]["l"])


def t_plaque(p, pal, d):
    W, H = p.W, p.H
    bw = W - 12
    x = 6
    oh = min(H - 8, 26)
    y = H - oh - 8
    sh(p, W // 2, H - 1, bw // 2, 2)
    p.fill(x + 2, H - 8, bw - 4, 7, PAL["stone"]["b"])
    p.hline(x + 2, H - 8, bw - 4, PAL["stone"]["l"])
    p.frame(x + 2, H - 8, bw - 4, 7, PAL["stone"]["o"])
    p.fill(x, y, bw, oh, PAL["stone"]["m"])
    p.frame(x, y, bw, oh, PAL["stone"]["o"])
    p.frame(x + 2, y + 2, bw - 4, oh - 4, PAL["yellow"]["b"])
    p.hline(x + 3, y + 3, bw - 6, PAL["stone"]["h"])
    for i in range(3):
        p.fill(x + 6 + i * (bw - 14) // 3, y + oh // 2 - 3, max(3, (bw - 20) // 4), 4,
               PAL["yellow"]["m"])
    p.fill(x + 3, y + oh, 3, 10, PAL["stone"]["d"])
    p.fill(x + bw - 6, y + oh, 3, 10, PAL["stone"]["d"])


def t_hazard(p, pal, d):
    """施工围挡：面板 + 斜向警示条 + 两只脚"""
    W, H = p.W, p.H
    bw = W - 4
    x = 2
    oh = max(10, min(H - 6, int(H * 0.6)))
    y = H - oh - 4
    sh(p, W // 2, H - 1, bw // 2, 2)
    p.fill(x, y, bw, oh, PAL["yellow"]["m"])
    p.frame(x, y, bw, oh, PAL["yellow"]["o"])
    step = max(3, oh // 4)
    for i in range(-oh, bw + oh):
        if (i // step) % 2 == 0:
            for t in range(step):
                xx = x + i + t
                yy = y + t
                if x <= xx < x + bw and y <= yy < y + oh:
                    p.put(xx, yy, PAL["dark"]["o"])
    p.hline(x + 1, y + 1, bw - 2, PAL["yellow"]["h"])
    p.hline(x + 1, y + oh - 2, bw - 2, PAL["yellow"]["b"])
    # 两只脚
    leg = max(3, H - y - oh)
    for lx in (x + 1, x + bw - 4):
        p.fill(lx, y + oh, 3, leg, PAL["dark"]["d"])
        p.vline(lx, y + oh, leg, PAL["dark"]["o"])


TPL = {
    "desk": t_desk, "podium": t_podium, "counter": t_counter, "cabinet": t_cabinet,
    "metal": t_metal, "safe": t_safe, "shelf": t_shelf, "shelfwrap": t_shelf_wrap,
    "bin": t_bin, "crate": t_crate, "cratestack": t_crate_stack,
    "appliance": t_appliance, "pile": t_pile, "scaffold": t_scaffold,
    "board": t_board, "stand": t_stand, "lamp": t_lamp, "abacus": t_abacus,
    "clock": t_clock, "books": t_books, "quilt": t_quilt, "bed": t_bed,
    "sofa": t_sofa, "stage": t_stage, "stairs": t_stairs, "tree": t_tree,
    "flowerbed": t_flowerbed, "mailbox": t_mailbox, "broom": t_broom,
    "mop": t_mop, "rocking": t_rocking, "cart": t_cart,
    "tub": t_tub, "toilet": t_toilet, "shower": t_shower,
    "shed": t_shed, "millstone": t_millstone, "thermos": t_thermos,
    "flagpole": t_flagpole, "plaque": t_plaque, "hazard": t_hazard,
}

def t_decal(p, pal, d):
    """地面贴片：跑道（红色胶面 + 白色分道虚线 + 深色边）"""
    W, H = p.W, p.H
    y = H - TILE - 1
    x = 1
    w = W - 2
    h = TILE
    track = C("#A8574A")
    track_l = C("#C0705C")
    track_d = C("#5A2A24")
    p.fill(x, y, w, h, track)
    p.hline(x, y, w, track_l)
    p.hline(x, y + h - 1, w, track_d)
    p.vline(x, y, h, track_d)
    p.vline(x + w - 1, y, h, track_d)
    for i in range(0, w, 5):
        p.put(x + 2 + i, y + 4 + (i * 7) % 8, track_l)
        p.put(x + 3 + i, y + 12 + (i * 5) % 10, track_d)
        p.put(x + 1 + i, y + 20 + (i * 3) % 9, track_l)
    for i in range(0, w - 6, 8):
        p.fill(x + 2 + i, y + 10, 5, 1, C("#E4DACA"))
        p.fill(x + 6 + i, y + 22, 5, 1, C("#E4DACA"))


def t_bucket(p, pal, d):
    """水桶"""
    W, H = p.W, p.H
    cx = W // 2
    sh(p, cx, H - 1, 9, 2)
    oh = 22
    bw = 18
    x = cx - bw // 2
    y = H - oh - 1
    # 桶身梯形
    for i in range(oh):
        ins = i // 7
        p.fill(x + ins, y + i, bw - ins * 2, 1, PAL["metal"]["b"] if i < oh - 4 else PAL["metal"]["d"])
    p.vline(x + 2, y + 2, oh - 6, PAL["metal"]["l"])
    p.hline(x, y, bw, PAL["metal"]["o"])
    p.hline(x + 2, y + oh - 2, bw - 4, PAL["metal"]["o"])
    # 提梁
    p.hline(x + 1, y - 5, bw - 2, PAL["metal"]["o"])
    p.put(x + 1, y - 4, PAL["metal"]["o"])
    p.put(x + bw - 2, y - 4, PAL["metal"]["o"])
    # 水面
    p.hline(x + 2, y + 1, bw - 4, PAL["blue"]["b"])


def t_stove(p, pal, d):
    """蜂窝煤炉"""
    W, H = p.W, p.H
    cx = W // 2
    oh = min(H - 4, 26 + 12 * (p.th - 1))
    y = H - oh
    sh(p, cx, H - 1, 10, 2)
    bw = 20
    x = cx - bw // 2
    # 炉体
    p.fill(x, y + 6, bw, oh - 6, PAL["stone"]["b"])
    p.frame(x, y + 6, bw, oh - 6, PAL["stone"]["o"])
    for i in range(6, oh - 2, 5):
        p.hline(x + 1, y + i, bw - 2, PAL["stone"]["d"])
    # 炉口（顶面）
    ell(p, cx, y + 6, bw // 2, 4, PAL["stone"]["o"])
    ell(p, cx, y + 6, bw // 2 - 1, 3, PAL["stone"]["l"])
    ell(p, cx, y + 6, 5, 2, PAL["dark"]["b"])
    # 炉膛火光
    p.hline(cx - 3, y + 6, 7, PAL["red"]["m"])
    p.put(cx, y + 6, PAL["yellow"]["l"])
    # 灰门
    p.fill(cx - 5, y + oh - 14, 10, 8, PAL["dark"]["d"])
    p.frame(cx - 5, y + oh - 14, 10, 8, PAL["dark"]["o"])
    p.hline(cx - 3, y + oh - 10, 6, PAL["grey"]["m"])
    # 烟囱
    p.fill(cx - 3, y - 2, 7, 9, PAL["metal"]["b"])
    p.frame(cx - 3, y - 2, 7, 9, PAL["metal"]["o"])
    # 煤夹
    p.fill(x + bw - 2, H - 12, 6, 2, PAL["metal"]["d"])


def t_sign(p, pal, d):
    """小招牌 / 指示牌 / 警示牌"""
    W, H = p.W, p.H
    st = d.get("style", "plate")
    bw = min(W - 8, 24 + 6 * (p.tw - 1))
    x = (W - bw) // 2
    oh = 16
    y = H - 34
    sh(p, W // 2, H - 1, bw // 2, 2)
    # 立柱
    p.fill(W // 2 - 1, y + oh, 3, 34 - oh, PAL["grey"]["d"])
    p.vline(W // 2 + 1, y + oh, 34 - oh, PAL["grey"]["o"])
    if st == "warn":
        p.fill(x, y, bw, oh, PAL["yellow"]["m"])
        p.frame(x, y, bw, oh, PAL["yellow"]["o"])
        # 三角警告
        for i in range(7):
            p.hline(x + bw // 2 - i, y + 4 + i, i * 2 + 1, PAL["dark"]["o"])
        p.fill(x + bw // 2 - 1, y + 6, 3, 3, PAL["yellow"]["m"])
        p.put(x + bw // 2, y + 10, PAL["yellow"]["m"])
    elif st == "arrow":
        p.fill(x, y, bw, oh, PAL["blue"]["b"])
        p.frame(x, y, bw, oh, PAL["blue"]["o"])
        p.hline(x + 1, y + 1, bw - 2, PAL["blue"]["l"])
        cy = y + oh // 2
        p.fill(x + 4, cy - 1, bw - 12, 2, PAL["white"]["paper"])
        for i in range(4):
            p.fill(x + bw - 10 + i, cy - 4 + i, 2, 1, PAL["white"]["paper"])
            p.fill(x + bw - 10 + i, cy + 3 - i, 2, 1, PAL["white"]["paper"])
    elif st == "small":
        # 招牌小字：一块小牌 + 两行色块
        p.fill(x, y, bw, oh, PAL["wood"]["b"])
        p.frame(x, y, bw, oh, PAL["wood"]["o"])
        p.hline(x + 1, y + 1, bw - 2, PAL["wood"]["l"])
        for i in range(2):
            p.fill(x + 4, y + 5 + i * 5, max(3, bw - 12 - i * 4), 2, PAL["yellow"]["m"])
    elif st == "old":
        # 旧招牌板：木牌 + 划痕
        p.fill(x, y, bw, oh, PAL["wood"]["b"])
        p.frame(x, y, bw, oh, PAL["wood"]["o"])
        p.hline(x + 1, y + 1, bw - 2, PAL["wood"]["l"])
        for i in range(3):
            p.fill(x + 3, y + 4 + i * 4, bw - 8 - (i % 2) * 4, 1, PAL["wood"]["d"])
        p.put(x + bw - 5, y + 13, PAL["dark"]["d"])
    else:
        p.fill(x, y, bw, oh, PAL["white"]["b"])
        p.frame(x, y, bw, oh, PAL["grey"]["o"])
        p.hline(x + 1, y + 1, bw - 2, PAL["white"]["paper"])
        paper_marks(p, x + 2, y + 2, bw - 4, oh - 4, PAL["grey"], rows=2)


def t_bike(p, pal, d):
    """自行车 / 摩托车（2x1）"""
    W, H = p.W, p.H
    r = 8
    y = H - r - 3
    cx1, cx2 = r + 3, W - r - 3
    sh(p, W // 2, H - 1, W // 2 - 4, 2)
    for cx in (cx1, cx2):
        ell(p, cx, y, r + 0.7, r + 0.7, PAL["dark"]["o"])
        for rr in range(r - 1, 0, -1):
            ell(p, cx, y, rr, rr, PAL["dark"]["b"] if rr > r - 3 else (0, 0, 0, 0))
        p.put(cx, y, PAL["metal"]["m"])
    # 车架：两条斜梁
    for t in range(int(cx2 - cx1) + 1):
        xx = cx1 + t
        yy = y - 6 - int(4 * math.sin(math.pi * t / max(1, cx2 - cx1)))
        p.put(xx, yy, PAL["red"]["b"])
        p.put(xx, yy + 1, PAL["red"]["d"])
    p.vline(cx1 + 1, y - 7, 7, PAL["red"]["b"])
    p.vline(cx2 - 1, y - 7, 7, PAL["red"]["b"])
    # 车把
    p.fill(cx2 - 5, y - 15, 7, 2, PAL["dark"]["d"])
    p.vline(cx2 - 1, y - 13, 7, PAL["metal"]["m"])
    # 座
    p.fill(cx1 + 1, y - 15, 8, 3, PAL["dark"]["d"])
    p.hline(cx1 + 1, y - 15, 8, PAL["dark"]["m"])
    if d.get("motor"):
        p.fill(cx1 + 3, y - 9, 15, 7, PAL["red"]["m"])
        p.frame(cx1 + 3, y - 9, 15, 7, PAL["red"]["o"])
        p.hline(cx1 + 4, y - 8, 13, PAL["red"]["l"])
        for i in range(3):
            p.hline(cx1 + 5 + i * 4, y - 4, 2, PAL["dark"]["o"])


def t_tvcab(p, pal, d):
    t_cabinet(p, pal, d)


# ---------------------------------------------------------------- 规格表
# 名字 -> (id 前缀, 调色板, 模板, detail)
SPECS = {
    # ===== 学校 =====
    "跑道": ("paodao", "sand", "decal", {}),
    "课桌": ("kezhuo", "wood", "desk", {"drawer": True}),
    "黑板": ("heiban", "wood", "board", {"style": "black"}),
    "讲台": ("jiangtai", "wood", "podium", {}),
    "课程表": ("kechengbiao", "wood", "board", {"style": "paper"}),
    "书包架": ("shubaijia", "wood", "shelf", {"rows": 3, "acc": [C("#B35F4A"), C("#74843F"), C("#3A3A50"), C("#C39A52")]}),
    "荣誉榜": ("rongyubang", "wood", "board", {"style": "red"}),
    "宣传栏": ("xuanchuanlan", "wood", "board", {"style": "cork"}),
    "公告板": ("gonggaoban", "wood", "board", {"style": "cork"}),
    "标语牌": ("biaoyupai", "red", "board", {"style": "redcloth"}),
    "捐建牌匾": ("juanjianpaibian", "stone", "plaque", {}),
    "旗杆": ("qigan", "metal", "flagpole", {}),
    "升旗台": ("shengqitai", "stone", "stage", {}),
    "主席台": ("zhuxitai", "wood", "stage", {"carpet": True}),
    "红绸横幅": ("hongchou", "red", "board", {"style": "redcloth"}),
    "坐便器": ("zuobianqi", "white", "toilet", {"v": "sit"}),
    "水冲蹲便器": ("shuichongdunbianqi", "white", "toilet", {"v": "squat"}),
    "淋浴": ("linyu", "white", "shower", {}),
    "洗衣机": ("xiyiji", "white", "appliance", {"v": "washer"}),
    "被褥": ("beiru", "cloth", "quilt", {}),
    "工棚铺": ("gongpengpu", "wood", "bed", {}),
    "摇摇马": ("yaoyaoma", "paper", "rocking", {}),
    "童车展示": ("tongchezhaoshi", "blue", "bike", {}),
    "儿童自行车": ("ertongzixingche", "metal", "bike", {}),
    "账本堆": ("zhangbendui", "paper", "books", {}),
    "算盘": ("suanpan", "wood", "abacus", {}),
    "算盘盒": ("suanpanhe", "wood", "abacus", {}),
    "旧挂钟": ("jiuguazhong", "wood", "clock", {}),
    "档案柜": ("dangangui", "metal", "metal", {"drawers": 3}),
    "文件柜": ("wenjiangui", "metal", "metal", {}),
    "储物柜": ("chuwugui", "metal", "metal", {}),
    "铁皮柜": ("tiepigui", "metal", "metal", {"drawers": 4}),
    "保险柜": ("baoxiangui", "metal", "safe", {}),
    "保险箱": ("baoxianxiang", "metal", "safe", {}),
    "打印机": ("dayinji", "grey", "appliance", {"v": "printer"}),
    "电脑": ("diannao", "grey", "appliance", {"v": "pc"}),
    "电话": ("dianhua", "grey", "appliance", {"v": "phone"}),
    "彩电": ("caidian", "grey", "appliance", {"v": "tv"}),
    "电视柜": ("dianshigui", "wood", "cabinet", {"tv": True, "doors": 1}),
    "彩电柜": ("caidiangui", "wood", "cabinet", {"tv": True, "doors": 1}),
    "沙发": ("shafa", "cloth", "sofa", {}),
    "衣帽架": ("yimaojia", "wood", "stand", {"v": "coat"}),
    "晾衣架": ("liangyijia", "wood", "stand", {"v": "coat"}),
    "脸盆架": ("lianpenjia", "wood", "stand", {"v": "basin"}),
    "伞架": ("sanjia", "metal", "stand", {"v": "umbrella"}),
    "安全帽架": ("anquanmaojia", "metal", "stand", {"v": "helmet"}),
    "电钻台": ("dianzuantai", "wood", "stand", {"v": "drill"}),
    "煤油灯": ("meiyoudeng", "metal", "lamp", {"v": "oil"}),
    "旧台灯": ("jiutaideng", "metal", "lamp", {"v": "desk"}),
    "床头灯": ("chuangtoudeng", "metal", "lamp", {"v": "desk"}),
    "暖水瓶": ("nuanshuiping", "red", "thermos", {}),
    "扫帚": ("saozhou", "yellow", "broom", {}),
    "扫把": ("saoba", "yellow", "broom", {}),
    "拖把": ("tuoba", "wood", "mop", {}),
    "信报箱": ("xinbaoxiang", "blue", "mailbox", {}),
    "花坛": ("huatan", "stone", "flowerbed", {}),
    "衣帽架_": ("", "", "", {}),
    # ===== 店面 / 货架 =====
    "货架": ("huojia", "wood", "shelf", {"rows": 3}),
    "未拆封货架": ("weichaifengfenghuojia", "wood", "shelfwrap", {}),
    "老货柜": ("laohuogui", "wood", "cabinet", {"doors": 3}),
    "收银台": ("shouyintai", "wood", "counter", {"register": True}),
    "剪彩台": ("jiancaitai", "red", "counter", {"cloth": True}),
    "旧招牌架": ("jiuzhaopaijia", "wood", "sign", {"style": "old"}),
    "旧招牌板": ("jiuzhaopaiban", "wood", "sign", {"style": "old"}),
    "招牌小字": ("zhaopaixiaozi", "wood", "sign", {"style": "small"}),
    "货箱": ("huoxiang", "crate", "crate", {}),
    "货箱堆": ("huoxiangdui", "crate", "cratestack", {}),
    "纸箱": ("zhixiang", "crate", "crate", {"brace": False, "lid": True}),
    "纸箱堆": ("zhixiangdui", "crate", "cratestack", {}),
    "拆封样品": ("chaifengyangpin", "crate", "crate", {"brace": False}),
    "工具箱": ("gongjuxiang", "crate", "crate", {}),
    "梳妆台": ("shuzhuangtai", "wood", "cabinet", {"mirror": True, "doors": 1}),
    "捐款箱": ("juankuanxiang", "wood", "crate", {}),
    # ===== 工地 =====
    "脚手架": ("jiaoshoujia", "metal", "scaffold", {}),
    "砂堆": ("shadui", "sand", "pile", {"v": "sand"}),
    "水泥袋堆": ("shuinidaidui", "bag", "pile", {"v": "bags"}),
    "石料堆": ("shiliaodui", "stone", "pile", {"v": "stone"}),
    "建材堆": ("jiancaidui", "bag", "pile", {"v": "mixed"}),
    "钢筋堆": ("gangjindui", "metal", "pile", {"v": "rebar"}),
    "木料堆": ("muliaodui", "wood", "pile", {"v": "lumber"}),
    "瓷砖堆": ("cizhuandui", "white", "pile", {"v": "tiles"}),
    "砖垛": ("zhuanduo", "red", "pile", {"v": "bricks"}),
    "煤球堆": ("meiqiudui", "dark", "pile", {"v": "coal"}),
    "水泥库": ("shuiniku", "stone", "shed", {}),
    "砂浆搅拌机": ("shajiangjiaobanji", "yellow", "appliance", {"v": "mixer"}),
    "灰浆槽": ("huijiangcao", "metal", "tub", {}),
    "运料斗": ("yunliaodou", "metal", "tub", {}),
    "手推车": ("shoutuiche", "wood", "cart", {"hopper": True}),
    "板车": ("banche", "wood", "cart", {}),
    "上磨盘": ("shangmopan", "stone", "millstone", {}),
    "施工围挡": ("shigongweidang", "yellow", "hazard", {}),
    "施工公告栏": ("shigonggonggaolan", "blue", "board", {"style": "blue"}),
    "警示牌": ("jingshipai", "yellow", "sign", {"style": "warn"}),
    "指示牌": ("zhishipai", "blue", "sign", {"style": "arrow"}),
    "图纸桌": ("tuzhizhuo", "wood", "desk", {"blueprint": True}),
    "办公桌": ("bangongzhuo", "wood", "desk", {"drawer": True}),
    # ===== 四色垃圾桶 =====
    "可回收垃圾桶": ("kehuishoulajitong", "blue", "bin", {}),
    "有害垃圾桶": ("youhailajitong", "red", "bin", {}),
    "厨余垃圾桶": ("chuyulajitong", "green", "bin", {}),
    "其他垃圾桶": ("qitalajitong", "grey", "bin", {}),
    # ===== 起居 =====
    "床": ("chuang", "wood", "bed", {}),
    "大柜": ("dagui", "wood", "cabinet", {}),
    "楼梯": ("louti", "wood", "stairs", {}),
    "立式空调": ("lishikongtiao", "white", "appliance", {"v": "ac"}),
    "冰箱": ("bingxiang", "white", "appliance", {"v": "fridge"}),
    "电冰箱": ("dianbingxiang", "white", "appliance", {"v": "fridge"}),
    "饮水机": ("yinshuiji", "white", "appliance", {"v": "water"}),
    "庭院石榴": ("tingyuanshiliu", "wood", "tree", {}),
    "庭树石榴": ("tingshushiliu", "wood", "tree", {}),
    "蜂窝煤炉": ("fengwomeilu", "stone", "stove", {}),
    "水桶": ("shuitong", "metal", "bucket", {}),
    "木工台": ("mugongtai", "wood", "desk", {}),
    "摩托车": ("motuoche", "red", "bike", {"motor": True}),
    "自行车": ("zixingche", "metal", "bike", {}),
    "圆桌": ("yuanzhuo", "wood", "desk", {}),
    "餐桌": ("canzhuo", "wood", "desk", {}),
    "条几": ("tiaoji", "wood", "desk", {}),
    "门房桌": ("menfangzhuo", "wood", "desk", {}),
    "办公椅": ("bangongyi", "wood", "desk", {}),
    # 只补「主 manifest 没有同名同占地」的那一档（家具表里真实存在、原先靠最近尺寸顶替的）
    "书桌": ("shuzhuo_wide", "wood", "desk", {}),
    "账桌": ("zhangzhuo_wide", "wood", "desk", {}),
    "条案": ("tiaoan_wide", "wood", "desk", {}),
    "长凳": ("changdeng_wide", "wood", "desk", {"bench": True}),
    "双人床": ("shuangrenchuang_wide", "wood", "bed", {}),
    "大床": ("dachuang", "lac", "bed", {}),
    "床": ("chuang", "lac", "bed", {}),
    "木箱": ("muxiang_wide", "crate", "crate", {}),
    "水缸": ("shuigang_wide", "stone", "tub", {}),
    "酒坛": ("jiutan_wide", "stone", "tub", {}),
    "碗柜": ("wangui_narrow", "wood", "cabinet", {}),
    "衣柜": ("yigui_narrow", "wood", "cabinet", {}),
}

# 别名：名字 -> 现有 short（或 {尺寸: short}），命中即复用既有 PNG（零像素）
ALIASES = {
    "太师椅": "椅",
    "椅子": "椅",
    "办公椅_": "椅",
    "工地椅": "椅",
    "折椅": "椅",
    "会客椅": "椅",
    "老板椅": "椅",
    "方凳": "凳",
    "马扎": "凳",
    "小板凳": "凳",
    "茶几": "方桌",
    "条几_": "小桌",
    "床头柜": "矮柜",
    "大衣柜": "衣柜",
    "旧衣柜": "衣柜",
    "大柜_": "衣柜",
    "橱柜": "碗柜",
    "茶水柜": "矮柜",
    "鞋柜": "矮柜",
    "算盘柜": "矮柜",
    "洗手台": "洗手盆",
    "鞋架": "置物台",
    "讲义筐": "箩筐",
    "废纸篓": "箩筐",
    "花篮": "花盆",
    "搪瓷盆": "瓷盆",
    "旧木箱": "木箱",
    "文件箱": "木箱",
    "捐款箱_": "木箱",
    "祖宗牌位": "牌位",
    "墙基暗龛": "暗龛",
    "圆桌_": "八仙桌",
    "庭树": "树",
    "图书角": {(1, 2): "书架", (2, 2): "书架"},
    "饭桌": {(2, 1): "小桌", (2, 2): "八仙桌"},
    "煤气灶": {(1, 1): "柴火灶", (2, 1): "灶台"},
    "账柜": "单据柜",
    "签到处": "账桌",
    "验粮台+取样铁管": "验粮台",
    "木跳板+记码牌": "跳板",
    "便民服务台": "服务台",
    "单据柜+算盘": "单据柜",
    "弃置石磨": "石磨",
    "水泥封层": "封层",
    "旧木床": "木床",
    "土坯灶台": "灶台",
    "堂屋地基痕迹": "堂屋地基",
    "倒塌的灶台残砖": "灶台残砖",
    "木工台_": "案板",
}
# 作者原图 shuangrenchuang_2x2 / shuangrenchuang_3x3 本身就是「几乎纯色的大红块」
# （白色枕片 + 顶边亮带 + 底边），大床 / 床 这两档改用自己的 bed 模板生成，
# 尺寸与占地严格一致 —— RUNTIME_ALIAS 里指向 props2/dachuang_WxH.png。

# ---------------------------------------------------------------- 注册后续定义的模板
TPL.update({
    "decal": t_decal, "bucket": t_bucket, "stove": t_stove,
    "sign": t_sign, "bike": t_bike, "tvcab": t_tvcab,
})


# ---------------------------------------------------------------- 数据
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def dump_json(path, obj):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def base_props():
    return load_json(BASE_MANIFEST).get("props", [])


def read_miss():
    """从探针导出的缺图表里读「名字 -> [(w,h)]」"""
    out = {}
    if not os.path.isfile(MISS_TXT):
        return out
    with open(MISS_TXT, "r", encoding="utf-8") as f:
        for line in f:
            if "|" not in line:
                continue
            parts = [x.strip() for x in line.split("|")]
            if len(parts) < 3 or not parts[0] or parts[0] == "name":
                continue
            sizes = set()
            for tok in parts[2].split():
                if "x" not in tok:
                    continue
                a, b = tok.split("x")
                a = a.split(":")[0]
                b = b.split(":")[0]
                try:
                    sizes.add((int(a), int(b)))
                except ValueError:
                    pass
            if sizes:
                out[parts[0]] = sorted(sizes)
    return out


def _walk_furn(node, out):
    if isinstance(node, dict):
        if "rect" in node and "name" in node:
            out.append(node)
            return
        for v in node.values():
            _walk_furn(v, out)
    elif isinstance(node, list):
        for v in node:
            _walk_furn(v, out)


def house_usage():
    """名字 -> (uses, [house ids])"""
    data = load_json(HOUSES)
    if isinstance(data, dict):
        hs = data.get("houses", list(data.values()))
    else:
        hs = data
    usage = {}
    for h in hs:
        if not isinstance(h, dict):
            continue
        hid = h.get("id") or h.get("sid") or ""
        furn = []
        _walk_furn(h.get("furniture", []), furn)
        for fr in furn:
            nm = fr.get("name")
            if not nm:
                continue
            u = usage.setdefault(nm, [0, set()])
            u[0] += 1
            if hid:
                u[1].add(hid)
    return {k: (v[0], sorted(v[1])) for k, v in usage.items()}


# 运行时短名对齐表：houses_data 里部分家具带 "short" 字段（被截短的词），
# world_view.gd:668 走 HouseShape.furniture_rects()，取的是 short || name，
# 所以运行时真正查的是这些截短键。探针（按 name）看不到它们，会误报命中。
# 键 = (运行时 short, w, h) -> 直接复用一张「尺寸刚好」的现成 PNG。
FORCE_GEN = [("床", 3, 3)]
RUNTIME_ALIAS = {
    ("大床", 2, 2): "assets/village/props2/dachuang_2x2.png",
    ("大床", 3, 3): "assets/village/props2/chuang_3x3.png",
    ("床", 3, 3): "assets/village/props2/chuang_3x3.png",
    ("柜", 1, 1): "assets/village/props2/yigui_narrow_1x1.png",
    ("妆台", 2, 1): "assets/village/props2/shuzhuangtai_2x1.png",
    ("单床", 2, 1): "assets/village/props/danrenchuang_2x1.png",
    ("煤炉", 1, 2): "assets/village/props2/fengwomeilu_1x2.png",
    ("便器", 1, 1): "assets/village/props2/shuichongdunbianqi_1x1.png",
    ("手盆", 1, 1): "assets/village/props/xishoupen_1x1.png",
    ("手台", 1, 1): "assets/village/props/xishoupen_1x1.png",
    ("桌", 2, 1): "assets/village/props/xiaozhuo_2x1.png",
    ("衣架", 1, 1): "assets/village/props2/liangyijia_1x1.png",
    ("石榴", 1, 2): "assets/village/props2/tingshushiliu_1x2.png",
    ("招牌", 2, 1): "assets/village/props2/jiuzhaopaiban_2x1.png",
    ("空调", 1, 1): "assets/village/props2/lishikongtiao_1x1.png",
    ("储物", 1, 1): "assets/village/props2/chuwugui_1x1.png",
    ("摩托", 2, 1): "assets/village/props2/motuoche_2x1.png",
}


def find_alias(short, w, h, props):
    for pr in props:
        if pr.get("short") == short and pr.get("w") == w and pr.get("h") == h:
            return pr
    return None


def all_pairs():
    """名字 -> [(w,h)]：扫 HousesData 全部栋的全部家具（不只探针报缺的那批）"""
    data = load_json(HOUSES)
    if isinstance(data, dict):
        hs = data.get("houses", list(data.values()))
    else:
        hs = data
    out = {}
    for h in hs:
        if not isinstance(h, dict):
            continue
        furn = []
        _walk_furn(h.get("furniture", []), furn)
        for fr in furn:
            nm = fr.get("name")
            r = fr.get("rect")
            if not nm or not isinstance(r, (list, tuple)) or len(r) < 4:
                continue
            out.setdefault(nm, set()).add((int(r[2]), int(r[3])))
    return {k: sorted(v) for k, v in out.items()}


def find_best(short, w, h, props):
    """复刻 AssetDraw.prop_match：同 short 里 |Δw|+|Δh| 最小者（并列取先出现的）"""
    best, bs = None, 1 << 30
    for pr in props:
        if pr.get("short") != short:
            continue
        sc = abs(int(pr.get("w", 0)) - w) + abs(int(pr.get("h", 0)) - h)
        if sc < bs:
            bs, best = sc, pr
    return best, bs


def resolve_plan():
    """-> (gen 列表 [(name,w,h)], alias 列表 [(name,w,h,base_prop)], 缺失列表)

    判定基准＝全栋家具的真实 (name,w,h)：只有当主 manifest 里「同名 short 且占地完全一致」
    的条目不存在时，才算需要补图/补别名。这样也不会漏掉探针没报的尺寸档
    （例如 shen_a3 的大床 3x3：探针只报了 2x2，但游戏里确实有 3x3 一件）。
    """
    pads = all_pairs()
    props = base_props()
    gen, al, none = [], [], []
    for name in sorted(pads):
        a = ALIASES.get(name)
        for (w, h) in pads[name]:
            best, score = find_best(name, w, h, props)
            if best is not None and score == 0:
                continue          # 主 manifest 已有占地完全一致的贴图，不动
            short = None
            if isinstance(a, dict):
                short = a.get((w, h))
            elif isinstance(a, str):
                short = a
            tgt = find_alias(short, w, h, props) if short else None
            if tgt is not None:
                al.append((name, w, h, tgt))
            elif name in SPECS:
                gen.append((name, w, h))
            else:
                none.append((name, w, h))
    # 强制补画：大床/床 的 3x3 档在 houses_data 里只以 short="床" 出现，
    # 不出来当 name，resolve_plan 的 name 循环扫不到，这里显式补一张。
    for forced in FORCE_GEN:
        if forced not in gen and forced[0] in SPECS:
            gen.append(forced)
    return gen, al, none


def draw_one(name, w, h):
    slug, palkey, tpl, detail = SPECS[name]
    pal = PAL[palkey]
    p = Pen(w, h, K)
    TPL[tpl](p, pal, detail)
    return p


def cmd_gen(only=None):
    gen, al, none = resolve_plan()
    if only:
        gen = [g for g in gen if g[0] in only]
        al = [g for g in al if g[0] in only]
    usage = house_usage()
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    entries = []
    n_new = 0
    for (name, w, h) in gen:
        p = draw_one(name, w, h)
        slug = SPECS[name][0]
        fn = "%s_%dx%d.png" % (slug, w, h)
        p.im.save(os.path.join(OUT_DIR, fn))
        uses, houses = usage.get(name, (0, []))
        entries.append({
            "id": "%s_%dx%d" % (slug, w, h), "name": name, "short": name,
            "w": w, "h": h, "px": [32, 32], "layer": "props", "zone": "house",
            "yard_building": False, "uses": uses, "houses": houses,
            "clue_houses": [], "path": "assets/village/props2/" + fn,
            "notes": ["art-furn 参数化生成：" + SPECS[name][2]],
            "code": "F%02d" % (len(entries) + 1),
        })
        n_new += 1
    for (name, w, h, tgt) in al:
        slug = SPECS[name][0] if name in SPECS else "al"
        uses, houses = usage.get(name, (0, []))
        entries.append({
            "id": "al_%s_%dx%d" % (slug, w, h), "name": name, "short": name,
            "w": w, "h": h, "px": [32, 32], "layer": "props", "zone": "house",
            "yard_building": False, "uses": uses, "houses": houses,
            "clue_houses": [], "path": tgt["path"],
            "notes": ["art-furn 别名复用：%s（%dx%d）" % (tgt.get("short"), w, h)],
            "code": "A%02d" % (len(entries) + 1),
        })
    for i, ((key, w, h), path) in enumerate(sorted(RUNTIME_ALIAS.items())):
        if only and key not in only:
            continue
        if not os.path.exists(os.path.join(ROOT, path)):
            print("RT_ALIAS_MISSING %s %dx%d %s" % (key, w, h, path))
            continue
        entries.append({
            "id": "rt_%02d_%dx%d" % (i, w, h), "name": key, "short": key,
            "w": w, "h": h, "px": [32, 32], "layer": "props", "zone": "house",
            "yard_building": False, "uses": 1, "houses": [],
            "clue_houses": [], "path": path,
            "notes": ["art-furn 运行时短名对齐：houses_data 的 short 字段"], 
            "code": "R%02d" % (i + 1),
        })
    dump_json(EXTRA_JSON, {"shell": {}, "props": entries, "scene": {},
                           "note": "art-furn 追加清单：别名复用 + props2 参数化生成。"
                                   "asset_draw.gd 的 props_by_short() 会与主清单合并。"})
    print("GEN_NEW=%d ALIAS=%d ENTRIES=%d MISSING=%d" % (n_new, len(al), len(entries), len(none)))
    if none:
        for t in none:
            print("UNRESOLVED %s %dx%d" % t)
    return entries


# ---------------------------------------------------------------- 拼图自检
def cmd_sheet(out=None, only=None, scale=2, cols=6, chunk=0, offset=0):
    entries = load_json(EXTRA_JSON).get("props", []) if os.path.isfile(EXTRA_JSON) else []
    if only:
        entries = [e for e in entries if e["name"] in only]
    if chunk:
        entries = entries[offset:offset + chunk]
    if not entries:
        print("SHEET_EMPTY")
        return None
    from PIL import ImageDraw
    cells = []
    for e in entries:
        fp = os.path.join(ROOT, e["path"].replace("/", os.sep))
        if not os.path.isfile(fp):
            continue
        im = Image.open(fp).convert("RGBA")
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        cells.append((e, im))
    cw = max(im.width for _, im in cells) + 10
    ch = max(im.height for _, im in cells) + 26
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGBA", (cw * cols, ch * rows), (44, 48, 56, 255))
    d = ImageDraw.Draw(sheet)
    for i, (e, im) in enumerate(cells):
        cx = (i % cols) * cw + (cw - im.width) // 2
        cy = (i // cols) * ch + 4
        sheet.paste(im, (cx, cy), im)
        d.text(((i % cols) * cw + 3, (i // cols) * ch + ch - 18),
               "%d %dx%d" % (i, e["w"], e["h"]), fill=(200, 220, 180, 255))
    out = out or os.path.join(LAB, "_furn_sheet.png")
    sheet.convert("RGB").save(out)
    # 名字图例
    leg = os.path.join(LAB, "_furn_sheet_legend.txt")
    with open(leg, "w", encoding="utf-8") as f:
        for i, (e, im) in enumerate(cells):
            f.write("%d\t%s\t%dx%d\t%s\n" % (i, e["name"], e["w"], e["h"], e["path"]))
    print("SHEET=%s CELLS=%d SIZE=%dx%d" % (out, len(cells), sheet.width, sheet.height))
    return out


# ---------------------------------------------------------------- 校验
def cmd_verify(verbose=False):
    entries = load_json(EXTRA_JSON).get("props", [])
    # 别名条目复用既有 props 的像素（原作者资产，不改），不参与 F2/F3 判定
    alias = [e for e in entries if not e["path"].startswith("assets/village/props2/")]
    entries = [e for e in entries if e["path"].startswith("assets/village/props2/")]
    bad = []
    for e in entries:
        fp = os.path.join(ROOT, e["path"].replace("/", os.sep))
        w, h = e["w"], e["h"]
        want = (w * TILE, h * TILE + TILE)
        im = Image.open(fp).convert("RGBA")
        err = []
        if im.size != want:
            err.append("size=%s want=%s" % (im.size, want))
        px = im.load()
        op = 0
        cols = {}
        for y in range(im.height):
            for x in range(im.width):
                c = px[x, y]
                if c[3] > 0:
                    op += 1
                    cols[c] = cols.get(c, 0) + 1
        ratio = op / float(im.width * im.height)
        if ratio <= 0.30:
            err.append("opaque=%.3f" % ratio)
        for cx, cy in ((0, 0), (im.width - 1, 0), (0, im.height - 1),
                       (im.width - 1, im.height - 1)):
            if px[cx, cy][3] != 0:
                err.append("corner@%d,%d" % (cx, cy))
        if len(cols) > 12:
            err.append("colors=%d" % len(cols))
        # 3x3 局部色数（防渐变）
        worst = 0
        for y in range(1, im.height - 1):
            for x in range(1, im.width - 1):
                loc = set()
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        loc.add(px[x + dx, y + dy])
                worst = max(worst, len(loc))
        if worst > 6:
            err.append("localcolors=%d" % worst)
        # 描边：暗色像素占比
        dark = 0
        for c, n in cols.items():
            lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
            if lum < 78:
                dark += n
        if dark == 0:
            err.append("no-outline")
        if verbose:
            print("  %-22s %2dx%d  opaque=%.2f colors=%2d local=%d dark=%d"
                  % (e["name"], w, h, ratio, len(cols), worst, dark))
        if err:
            bad.append((e["name"], w, h, err))
    print("VERIFY_TOTAL=%d BAD=%d ALIAS_SKIP=%d" % (len(entries), len(bad), len(alias)))
    for name, w, h, err in bad:
        print("BAD %s %dx%d %s" % (name, w, h, " ".join(err)))
    # 按模板统计失败，指导「画大一点」的定点修改
    tfail, ttot = {}, {}
    for e in entries:
        t = SPECS[e["name"]][2] if e["name"] in SPECS else "alias"
        ttot[t] = ttot.get(t, 0) + 1
    for name, w, h, err in bad:
        t = SPECS[name][2] if name in SPECS else "alias"
        tfail[t] = tfail.get(t, 0) + 1
    if tfail:
        print("TPL_FAIL " + " ".join("%s=%d/%d" % (t, tfail[t], ttot[t])
                                     for t in sorted(tfail)))
    return bad


def cmd_report():
    gen, al, none = resolve_plan()
    miss = read_miss()
    print("NAMES=%d PAIRS=%d" % (len(miss), sum(len(v) for v in miss.values())))
    print("GEN_PAIRS=%d ALIAS_PAIRS=%d UNRESOLVED=%d" % (len(gen), len(al), len(none)))
    tpl_count = {}
    for (name, w, h) in gen:
        t = SPECS[name][2]
        tpl_count[t] = tpl_count.get(t, 0) + 1
    for t in sorted(tpl_count):
        print("  TPL %-12s %d" % (t, tpl_count[t]))
    gen_names = sorted(set(g[0] for g in gen))
    al_names = sorted(set(g[0] for g in al))
    print("GEN_NAMES=%d %s" % (len(gen_names), ",".join(gen_names)))
    print("ALIAS_NAMES=%d %s" % (len(al_names), ",".join(al_names)))
    if none:
        for t in none:
            print("UNRESOLVED %s %dx%d" % t)


def cmd_detail(only):
    """给已生成的 props2 png 补「材质细节层」（2026-11-30 furn-art2）。

    ⚠️ 为什么不在这里重画：本文件的 `PAL` 与磁盘上的 props2 png **不是同一套颜色**
    （png 木系是 `#392A16/#5A4226/#7C5E3B/#997344/#BA9659`，PAL wood 是
    `#3D2B14/#5F4423/#836038/#A2763F/#E0BD76`；`git log -S'392A16'` 全库无命中，
    说明这批 png 不是当前版本脚本产出的）。走 `gen` 会把 144 张整体换色，
    而这次任务只要求「补结构线」，不动色板 —— 所以细节层以磁盘 png 为底图叠加。

    实现全在 `lab/_furn2_detail.py`（材质分派 + 1px 细节）与 `lab/_furn2_regen.py`
    （批量、幂等、原地写回）。这里只做入口，方便以后 `gen` 之后顺手补一遍。
    """
    import importlib.util
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("_furn2_regen",
                                                  os.path.join(here, "_furn2_regen.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.main(["gen"] + (["--slugs", ",".join(sorted(only))] if only else []))


def main():
    args = sys.argv[1:]
    cmd = args[0] if args else "report"
    only = None
    out = None
    scale = 2
    chunk = 0
    offset = 0
    i = 1
    while i < len(args):
        a = args[i]
        if a == "--only":
            i += 1
            only = set(x for x in args[i].split(",") if x)
        elif a == "--out":
            i += 1
            out = args[i]
        elif a == "--scale":
            i += 1
            scale = int(args[i])
        elif a == "--chunk":
            i += 1
            chunk = int(args[i])
        elif a == "--offset":
            i += 1
            offset = int(args[i])
        i += 1
    if cmd in ("gen", "report", "verify", "detail"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if cmd == "gen":
        cmd_gen(only)
    elif cmd == "detail":
        cmd_detail(only)
    elif cmd == "sheet":
        cmd_sheet(out, only, scale, 6, chunk, offset)
    elif cmd == "verify":
        cmd_verify(verbose="--v" in args)
    elif cmd == "report":
        cmd_report()
    else:
        print("usage: gen|detail|sheet|verify|report")


if __name__ == "__main__":
    main()