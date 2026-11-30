from PIL import Image
for n in ('yard_shen_a4_gate','yard_shen_a5_new_gate'):
    im = Image.open(r'lab/_shots/%s.png' % n)
    box = (520, 250, 780, 430)
    im.crop(box).resize((260*3, 180*3), Image.NEAREST).save(r'lab/_shots/zoom_%s.png' % n)
    print(n, im.size, '-> zoom saved')
