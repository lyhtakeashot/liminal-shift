from PIL import Image
from collections import Counter

def stats(p):
    im = Image.open(p).convert('RGBA')
    px = list(im.getdata())
    op = [(r, g, b) for r, g, b, a in px if a > 0]
    c = Counter(op)
    print('==', p, im.size, 'opaque', len(op))
    for col, n in c.most_common(14):
        print('   #%02x%02x%02x' % col, col, n)

for p in ['assets/village/scene/dam.png',
          'assets/village/scene/wall_courtyard.png',
          'assets/village/scene/ground_a4_tiles_l8.png',
          'assets/village/scene/ground_a5_tiles_l8.png',
          'assets/village/scene/road_a5_tiles_l8.png']:
    stats(p)

# crop dam area from probe screenshot and zoom
im = Image.open('lab/_shots/probe_dam_a5.png')
# dam rect world [704,96,256,128]; player at (832,340) centered in 1280x720 -> offset
# screen = world - player + (640,360)  (assumption camera centered)
ox, oy = 832 - 640, 340 - 360
box = (704 - ox, 96 - oy, 704 - ox + 256, 96 - oy + 128)
crop = im.crop(box)
crop.resize((crop.width * 4, crop.height * 4), Image.NEAREST).save('lab/_shots/probe_dam_zoom.png')
print('zoom', box)