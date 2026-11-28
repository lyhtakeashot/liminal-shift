# -*- coding: utf-8 -*-
"""打印场景里「没有 texture 行」的节点块，用来搞清 HEAD 与工作区那 96 个节点差在哪。"""
import re
import subprocess
import sys

p = sys.argv[1] if len(sys.argv) > 1 else 'scenes/world/world_a1_1926.tscn'
src = sys.argv[2] if len(sys.argv) > 2 else 'HEAD'
text = (subprocess.run(['git', 'show', 'HEAD:' + p], capture_output=True).stdout.decode('utf-8')
        if src == 'HEAD' else open(p, encoding='utf-8').read())

blocks = re.split(r'(?=^\[node )', text, flags=re.M)
noTex = [b for b in blocks if b.startswith('[node ') and '\ntexture =' not in b]
print('%s %s：nodes=%d 无纹理=%d' % (p, src, len(blocks) - 1, len(noTex)))
for b in noTex[:3]:
    print('-' * 60)
    print('\n'.join(b.split('\n')[:8]))
from collections import Counter  # noqa: E402
print('-' * 60)
print(Counter(re.match(r'\[node name="([^"]+)" type="([^"]+)"', b).group(2) for b in noTex))
print(Counter(re.match(r'\[node name="([^"]+)"', b).group(1).split('_')[0] for b in noTex).most_common(8))