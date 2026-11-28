# -*- coding: utf-8 -*-
"""打印 frames.json 里某段原文（定位用）。用法: python lab/_v7_peek.py 关键词 前 后"""
import io
import sys

sys.stdout.reconfigure(encoding='utf-8')
key = sys.argv[1]
before = int(sys.argv[2]) if len(sys.argv) > 2 else 600
after = int(sys.argv[3]) if len(sys.argv) > 3 else 400
s = io.open('data/frames.json', encoding='utf-8').read()
i = s.find(key)
print('found at', i, 'total', len(s))
print(s[max(0, i - before):i + after])