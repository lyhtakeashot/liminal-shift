import os, sys, io, json
from PIL import Image, ImageDraw
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

root = '美术资产'
files = []
for dp, dn, fn in os.walk(root):
    for f in sorted(fn):
        if f.lower().endswith('.png'):
            files.append(os.path.join(dp, f).replace(os.sep, '/'))
files.sort()

CELL, PAD, COLS = 140, 4, 10
rows = (len(files) + COLS - 1) // COLS
sheet = Image.new('RGBA', (COLS * (CELL + PAD) + PAD, rows * (CELL + PAD + 14) + PAD), (60, 60, 60, 255))
d = ImageDraw.Draw(sheet)
for i, p in enumerate(files):
    im = Image.open(p).convert('RGBA')
    w, h = im.size
    sc = min((CELL - 4) / w, (CELL - 4) / h, 4.0)
    if sc > 1.0:
        sc = max(1.0, min(sc, 4.0))
    im2 = im.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.NEAREST)
    col, row = i % COLS, i // COLS
    x = PAD + col * (CELL + PAD)
    y = PAD + row * (CELL + PAD + 14)
    bg = Image.new('RGBA', (CELL, CELL), (35, 35, 35, 255))
    bg.paste(im2, ((CELL - im2.size[0]) // 2, (CELL - im2.size[1]) // 2), im2)
    sheet.paste(bg, (x, y))
    d.text((x + 2, y + CELL + 2), '%d %dx%d' % (i + 1, w, h), fill=(255, 255, 255, 255))
sheet.save('lab/f3_shots/contact.png')
json.dump(files, open('lab/f3_files.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('cells', len(files), 'sheet', sheet.size)
for i, p in enumerate(files):
    print(i + 1, p)