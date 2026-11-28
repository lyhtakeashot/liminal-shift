import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_chibi_ai.py"
t=open(p,encoding="utf-8").read()
t=t.replace('''def cut_white(im, thr=238):
    px = im.convert("RGBA").load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if r > thr and g > thr and b > thr:
                px[x, y] = (0, 0, 0, 0)
    return im''','''def cut_white(im, tol=18):
    # JPEG 有压缩噪点，纯白阈值抠不干净 —— 以四角均值为底色，按容差抠
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    br = sum(c[0] for c in corners) / 4.0
    bg = sum(c[1] for c in corners) / 4.0
    bb = sum(c[2] for c in corners) / 4.0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if abs(r - br) < tol and abs(g - bg) < tol and abs(b - bb) < tol:
                px[x, y] = (0, 0, 0, 0)
    return im''')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched")
