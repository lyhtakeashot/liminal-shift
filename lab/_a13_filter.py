# -*- coding: utf-8 -*-
import io
lines = io.open('lab/_a13_dump.txt', encoding='utf-8').read().splitlines()
keep = [l for l in lines if '"road": true' not in l]
io.open('lab/_a13_dump_noroad.txt', 'w', encoding='utf-8').write('\n'.join(keep))
print(len(lines), len(keep))