from PIL import Image
import os
for sid in ('shen/a4_base.png','shen/a5_base.png'):
    p = os.path.join('assets/village/houses', sid)
    print(p, os.path.exists(p), Image.open(p).size if os.path.exists(p) else '')
    if os.path.exists(p):
        im = Image.open(p)
        im.crop((28*32, 32*32, 32*32, 35*32)).resize((128*6, 96*6), Image.NEAREST).save('lab/_shots/base_crop_%s.png' % sid.split('/')[1].replace('.png',''))
        # 采样门格中心色
        print('   gate cell px', im.getpixel((29*32+16, 33*32+48)))
