# -*- coding: utf-8 -*-
"""看看东街三个空房热点在五帧里的正文是否相同（决定 v7 要不要分年代写）。"""
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('data/frames.json', encoding='utf-8'))
for f in d['frames']:
    for h in f['hotspots']:
        if '空房' in h.get('title', ''):
            print(f['id'], h['pos'], len(h['text']))
            print('   ', h['text'])