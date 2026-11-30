# -*- coding: utf-8 -*-
import io, json, re
src = io.open('scripts/house_shape.gd', encoding='utf-8').read()
i = src.index('const CLUE_TEXTS')
# 找到该字典的收尾：行首 "\n}" 前
j = src.index('\n}\n', i)
block = src[i:j+3]
dg = io.open('scripts/diary_texts.gd', encoding='utf-8').read()
out = io.open('lab/_l10n_src_raw.txt','w',encoding='utf-8',newline='\n')
out.write(block)
out.write('\n\n########## diary_texts.gd ##########\n')
out.write(dg)
out.close()
print('clue_block_lines', block.count('\n'), 'diary_lines', dg.count('\n'))
print('frames_dump_bytes', len(io.open('lab/_l10n_frames_dump.txt',encoding='utf-8').read()))
