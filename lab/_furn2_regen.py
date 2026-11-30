#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_regen.py — furn-art2「1px 细节通道」施加器（只写 png，绝不碰 json）

默认（推荐）模式 `--from-png`：读**磁盘上现有的 props2 png**，施加细节通道后原位覆盖。
  为什么不用 `_mk_furn.py gen` 重画：
    a) `gen` 会整份重写 `_ref/art/_assets_extra/props_extra.json`（不在白名单里，
       且带 --only 时条目会被裁掉）；
    b) 更重要的是——现在磁盘上这批 png 的色阶（木系 #392A16/#5A4226/#7C5E3B/
       #997344/#BA9659）与 `_mk_furn.py` 里 PAL 的值（#3D2B14/#5F4423/#836038/
       #A2763F/#E0BD76）并不一致，即**当前脚本已经不能重现这批图**。若走 gen，
       144 张的每个像素都会变色，等于顺手做了一次全局换色 —— 用户要的是
       「补结构线」，不是换调色板。所以以现有 png 为底、只加 1px 细节。

`--render`：旧路径，draw_one 重画后再施加细节（仅供对比/排查，会变色）。

⚠️ 只能对同一张图跑**一次**：细节像素会把原先的大色面切成小块，第二次跑会按
   新块的形状再画一轮（实测 kezhuo 会多出 65 px、heiban 多出 143 px）。所以本脚本
   用 `lab/_shots/_furn2_done.json` 记下每张图处理后的 sha256，已处理过的直接
   SKIP_DONE；确实要重跑就 `--force`（配合 `git show HEAD:<path> > <path>` 先还原底图）。

用法:
  python lab/_furn2_regen.py --slugs paodao_1x1,kezhuo_2x1        # 覆盖 assets
  python lab/_furn2_regen.py --only 课桌,跑道                       # 按中文名
  python lab/_furn2_regen.py --all
  python lab/_furn2_regen.py --all --dry --out lab/_shots/f2_preview
"""
import hashlib
import json
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image

import _furn2_detail as DET
import _mk_furn as M

ROOT = M.ROOT
OUT_DIR = M.OUT_DIR
MANIFEST = os.path.join(M.LAB, "_shots", "_furn2_done.json")


def plan():
    """name -> [(slug_fn, w, h)]，只取 props2 生成件。"""
    gen, _al, _none = M.resolve_plan()
    m = {}
    for (name, w, h) in gen:
        slug = M.SPECS[name][0]
        m.setdefault(name, []).append(("%s_%dx%d" % (slug, w, h), w, h))
    return m


def build_todo(slugs=None, names=None):
    pm = plan()
    miss = []
    if names:
        todo = [(n, s, w, h) for n in names if n in pm for (s, w, h) in pm[n]]
        miss = [n for n in names if n not in pm]
    elif slugs:
        want = set(slugs)
        todo = [(n, s, w, h) for n in pm for (s, w, h) in pm[n] if s in want]
        have = set(t[1] for t in todo)
        miss = ["slug:" + s for s in slugs if s not in have]
    else:
        todo = [(n, s, w, h) for n in sorted(pm) for (s, w, h) in pm[n]]
    return todo, miss


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _load_manifest():
    if os.path.isfile(MANIFEST):
        with open(MANIFEST, "r", encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def _save_manifest(d):
    d = dict(sorted(d.items()))
    tmp = MANIFEST + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, MANIFEST)


def run(slugs=None, names=None, render=False, dry=False, out=None,
        verbose=True, force=False):
    todo, miss = build_todo(slugs, names)
    if not todo:
        print("REGEN_EMPTY")
        return 1
    dst_dir = out or OUT_DIR
    if not os.path.isdir(dst_dir):
        os.makedirs(dst_dir)
    done = {} if dry else _load_manifest()

    n_ok = n_skip = n_done = 0
    tot = {"refine": 0, "detail": 0, "merged": 0}
    for (name, fn, w, h) in todo:
        src = os.path.join(OUT_DIR, fn + ".png")
        if render:
            im = M.draw_one(name, w, h).im
        else:
            if not os.path.isfile(src):
                print("  MISS_PNG %s" % fn)
                n_skip += 1
                continue
            if not force and done.get(fn) == _sha(src):
                if verbose:
                    print("  %-22s SKIP_DONE（已处理过，见 _furn2_done.json）" % fn)
                n_done += 1
                continue
            im = Image.open(src).convert("RGBA")
        kind = DET.kind_of(M.SPECS[name][1], M.SPECS[name][0], M.SPECS[name][2])
        seed = zlib.crc32(fn.encode("utf-8")) & 0x7FFFFFFF
        im, st = DET.apply(im, kind, seed)
        want = (w * M.TILE, h * M.TILE + M.TILE)
        if im.size != want:
            print("SIZE_FAIL %-22s %s != %s" % (fn, im.size, want))
            n_skip += 1
            continue
        if verbose:
            print("  %-22s %-6s refine=%3d detail=%4d merged=%3d regs=%2d"
                  % (fn, kind, st["refine"], st["detail"], st["merged"],
                     st["regs"]))
        dst = os.path.join(dst_dir, fn + ".png")
        im.save(dst)
        if not dry:
            done[fn] = _sha(dst)
        n_ok += 1
        for k in tot:
            tot[k] += st[k]
    if not dry and n_ok:
        _save_manifest(done)
    print("REGEN_DONE files=%d skip=%d skip_done=%d mode=%s out=%s "
          "refine=%d detail=%d merged=%d"
          % (n_ok, n_skip, n_done, "render" if render else "from-png",
             os.path.relpath(dst_dir, ROOT), tot["refine"], tot["detail"],
             tot["merged"]))
    for m in miss:
        print("REGEN_MISS %s" % m)
    return n_ok


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = list(sys.argv[1:] if argv is None else argv)
    slugs = names = out = None
    dry = render = force = False
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--only":
            i += 1
            names = [x for x in args[i].split(",") if x]
        elif a == "--slugs":
            i += 1
            slugs = [x for x in args[i].split(",") if x]
        elif a == "--out":
            i += 1
            out = args[i]
        elif a == "--dry":
            dry = True
        elif a == "--render":
            render = True
        elif a == "--force":
            force = True
        i += 1
    if not args:
        print(__doc__)
        return
    if dry and not out:
        out = os.path.join(M.LAB, "_shots", "f2_preview")
    run(slugs=slugs, names=names, render=render, dry=dry, out=out, force=force)


if __name__ == "__main__":
    main()