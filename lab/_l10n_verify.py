# -*- coding: utf-8 -*-
"""校验 scripts/l10n_en.gd：覆盖 / 错字 / 空值 / 残留中文标点 / 占位符对齐。

用法：python lab/_l10n_verify.py
输出写 lab/_l10n_verify.txt（stdout 在 GBK 控制台会炸，中文一律落文件）。
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CJK_RE = re.compile(r'[\u4e00-\u9fff]')
BAD_PUNCT = '。，、「」“”‘’；：？！'
OUT = []


def say(s):
    OUT.append(s)


# ---------- GDScript 字符串字面量词法 ----------
def strip_comments(src):
    out = []
    i, n = 0, len(src)
    in_str = False
    while i < n:
        c = src[i]
        if in_str:
            if c == '\\' and i + 1 < n:
                out.append(src[i:i + 2])
                i += 2
                continue
            out.append(c)
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if c == '#':
            while i < n and src[i] != '\n':
                i += 1
            continue
        out.append(c)
        i += 1
    return ''.join(out)


ESC = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', '\\': '\\', "'": "'"}


def literals(src):
    """返回 [(start, end, text, decoded)]，只收 "..." 单行/多行普通字符串。"""
    res = []
    i, n = 0, len(src)
    while i < n:
        if src[i] != '"':
            i += 1
            continue
        j = i + 1
        buf = []
        while j < n:
            c = src[j]
            if c == '\\' and j + 1 < n:
                e = src[j + 1]
                if e == 'u':
                    buf.append(chr(int(src[j + 2:j + 6], 16)))
                    j += 6
                    continue
                buf.append(ESC.get(e, e))
                j += 2
                continue
            if c == '"':
                break
            buf.append(c)
            j += 1
        res.append((i, j + 1, src[i + 1:j], ''.join(buf)))
        i = j + 1
    return res


def pairs(src):
    """把扁平字典里相邻的 "key": "value" 取出来；key 后面紧跟 ':' 才算 key。"""
    lits = literals(src)
    out = []
    k = 0
    while k + 1 < len(lits):
        a, b = lits[k], lits[k + 1]
        between = src[a[1]:b[0]]
        if between.strip() == ':':
            out.append((a[3], b[3], a[2], b[2]))
            k += 2
        else:
            k += 1
    return out


# ---------- 源文本 ----------
def hotspots():
    data = json.load(io.open(os.path.join(ROOT, 'data/frames.json'), encoding='utf-8'))
    frames = data['frames'] if isinstance(data, dict) else data
    req = {}
    for fr in frames:
        fid = fr.get('id') or fr.get('frame') or '?'
        for idx, hs in enumerate(fr.get('hotspots', [])):
            req['hs-title:%s#%d' % (fid, idx)] = hs['title']
            req['hs-text:%s#%d' % (fid, idx)] = hs['text']
    return req


def clue_texts():
    src = strip_comments(io.open(os.path.join(ROOT, 'scripts/house_shape.gd'), encoding='utf-8').read())
    i = src.index('const CLUE_TEXTS')
    j = src.index('\n}\n', i)
    block = src[i:j]
    req = {}
    lits = literals(block)
    for k, (s, e, raw, dec) in enumerate(lits):
        nxt = block[e:].lstrip()
        is_key = nxt.startswith(':')
        if is_key and not dec.startswith('mill') and dec not in (
                'lu_house', 'zhou_house', 'shen_a2', 'zhou_a2', 'school', 'shen_a3',
                'lu_a3', 'zhou_a3', 'shen_a4', 'market', 'zhou_a4', 'toyshop'):
            req['clue-title:%s' % dec] = dec
        elif not is_key:
            req['clue-text:%d' % k] = dec
    return req


def diary_texts():
    src = io.open(os.path.join(ROOT, 'scripts/diary_texts.gd'), encoding='utf-8').read()
    req = {}
    for m in re.finditer(r'const (FAKE_MILL|RAW_MILL|ZHOU_LEDGER|ZHOU_EARLY|LU_FRAGMENT|LU_FRAGMENT_NOTE|ZHOU_NO_NOTE) := """(.*?)"""', src, re.S):
        name, body = m.group(1), m.group(2)
        for line in body.split('\n'):
            if line.strip():
                req['diary:%s:%s' % (name, line)] = line
    for m in re.finditer(r'"(假本 · 誊清|真本 · 原稿|原稿缺损|民国十六年 · 前页|民国三十五年 · 后页)"', src):
        req['diary-title:%s' % m.group(1)] = m.group(1)
    return req


def main():
    table_src = io.open(os.path.join(ROOT, 'scripts/l10n_en.gd'), encoding='utf-8').read()
    body_start = table_src.index('const EN := {')
    body_end = table_src.rindex('}')
    rows = pairs(table_src[body_start:body_end])

    keys = {}
    dups = []
    for zh, en, raw_zh, raw_en in rows:
        if zh in keys:
            dups.append(zh)
        keys[zh] = en

    req = {}
    req.update(hotspots())
    req.update(clue_texts())
    req.update(diary_texts())

    # 结局 / UI 字面量：要求表里的 key 在源码里逐字出现（防手抄错字）
    all_src = ''
    for d in ('scripts', 'data', '_ref'):
        for dirpath, _, files in os.walk(os.path.join(ROOT, d)):
            for f in files:
                if f.endswith('.gd') or f.endswith('.json'):
                    all_src += io.open(os.path.join(dirpath, f), encoding='utf-8', errors='ignore').read()

    say('== l10n_en.gd 表 ==')
    say('entries      : %d' % len(keys))
    say('duplicates   : %d %s' % (len(dups), dups if dups else ''))
    empty = [k for k, v in keys.items() if not v.strip()]
    say('empty values : %d %s' % (len(empty), empty[:8]))
    cjk = [(k, v) for k, v in keys.items() if CJK_RE.search(v)]
    say('CJK in value : %d' % len(cjk))
    for k, v in cjk[:10]:
        say('    %s -> %s' % (k, v))
    badp = [(k, v) for k, v in keys.items() if any(p in v for p in BAD_PUNCT)]
    say('CN punct     : %d' % len(badp))
    for k, v in badp[:10]:
        say('    %s -> %s' % (k, v))

    # 占位符对齐
    badf = []
    for k, v in keys.items():
        kf = re.findall(r'%(?:\d+\$)?[sd]', k)
        vf = re.findall(r'%(?:\d+\$)?[sd]', v)
        if sorted(kf) != sorted(vf):
            badf.append((k, kf, v))
    say('fmt mismatch : %d' % len(badf))
    for k, kf, v in badf:
        say('    %s %s -> %s' % (k, kf, v))

    # 覆盖
    miss = []
    for tag, zh in req.items():
        if zh not in keys:
            miss.append((tag, zh))
    say('')
    say('== 覆盖（源自源码/数据，共 %d 条）==' % len(req))
    say('missing      : %d' % len(miss))
    for tag, zh in miss:
        say('    [%s] %s' % (tag, zh))

    # 反向：表里的 key 若不是已知源串，多半是手抄错字
    known = set(req.values())
    known |= set(keys)  # 占位——下面单独判
    unknown = []
    for zh in keys:
        if zh in set(req.values()):
            continue
        parts = [p for p in zh.split('\n') if p.strip()] or [zh]
        if not all(p in all_src for p in parts):
            unknown.append(zh)
    say('unmatched key: %d（表里有、但源码/数据里找不到原文）' % len(unknown))
    for zh in unknown:
        say('    %s' % zh)

    say('')
    say('VERDICT %s' % ('PASS' if not (miss or dups or empty or cjk or badp or badf or unknown) else 'FAIL'))
    txt = '\n'.join(OUT)
    io.open(os.path.join(ROOT, 'lab/_l10n_verify.txt'), 'w', encoding='utf-8', newline='\n').write(txt)
    return 0 if 'VERDICT PASS' in txt else 1


if __name__ == '__main__':
    sys.exit(main())