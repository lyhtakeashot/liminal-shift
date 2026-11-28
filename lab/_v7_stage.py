# -*- coding: utf-8 -*-
"""只把我自己的 hunk 塞进 index，别把别人未提交的崖面变体改动带进 commit。

背景：`scripts/world_view.gd` 与 `scripts/asset_draw.gd` 里同时躺着两份未提交改动 ——
我的（院墙/院门渲染）和别人的（崖面 4×512 变体 `cliff_var()`）。`git add <file>`
会把整份工作区文件都塞进去，所以这里按 hunk 过滤：只保留正文里出现我这些关键词的
hunk，拼成一份补丁，再 `git apply --cached` 打进 index。工作区文件一个字节都不动，
对方的改动继续留在工作区。

用法: python lab/_v7_stage.py            # 干跑，打印选中的 hunk
      python lab/_v7_stage.py --apply    # 写补丁并 git apply --cached
"""
import subprocess
import sys

FILES = ['scripts/world_view.gd', 'scripts/asset_draw.gd']
MINE = ['院墙', '院门', 'wall_courtyard', '_draw_yard', '_mulc', 'yard_wall', 'yard_gate']
PATCH = 'lab/_v7_mine.patch'


def main():
    chunks = []
    for path in FILES:
        d = subprocess.run(['git', 'diff', '-U3', '--', path],
                           capture_output=True, text=True, encoding='utf-8').stdout
        lines = d.split('\n')
        head, hunks, cur = [], [], None
        for ln in lines:
            if ln.startswith('@@'):
                cur = [ln]
                hunks.append(cur)
            elif cur is None:
                head.append(ln)
            else:
                cur.append(ln)
        keep = [h for h in hunks if any(m in '\n'.join(h) for m in MINE)]
        print('%-30s hunks=%d keep=%d' % (path, len(hunks), len(keep)))
        for h in hunks:
            tag = 'KEEP' if h in keep else 'drop'
            print('   %s %s' % (tag, h[0]))
        if keep:
            chunks.append('\n'.join(head + [ln for h in keep for ln in h]))
    if not chunks:
        raise SystemExit('没有选中任何 hunk')
    patch = '\n'.join(chunks)
    if '--apply' not in sys.argv:
        print('\n--- dry run，补丁 %d 行（--apply 才写入）' % len(patch.split('\n')))
        return
    with open(PATCH, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(patch if patch.endswith('\n') else patch + '\n')
    r = subprocess.run(['git', 'apply', '--cached', '--verbose', PATCH],
                       capture_output=True, text=True, encoding='utf-8')
    print('APPLY rc=%d\n%s%s' % (r.returncode, r.stdout, r.stderr))


main()