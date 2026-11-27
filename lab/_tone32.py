"""把角色贴图的色调压到世界色系里（降饱和 + 压高光），让角色不再"贴"在画面上。

世界瓦片是低饱和土色（世界均值约 #6E6E5C），主角的白衬衫/金发/粉眼睛饱和度远高于它，
所以看着像贴纸。这里对角色做一次统一调色：

  饱和 ×SAT，明度 ×VAL，再向 WORLD_TINT 混 MIX。

    python lab/_tone32.py <in.png> <out.png> [--sat .72] [--val .92] [--mix .10]
"""

import sys

sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image

WORLD_TINT = (0x6E, 0x6A, 0x58)


def tone(im, sat=0.72, val=0.92, mix=0.10):
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            l = 0.299 * r + 0.587 * g + 0.114 * b
            r = l + (r - l) * sat
            g = l + (g - l) * sat
            b = l + (b - l) * sat
            r *= val
            g *= val
            b *= val
            r = r * (1 - mix) + WORLD_TINT[0] * mix
            g = g * (1 - mix) + WORLD_TINT[1] * mix
            b = b * (1 - mix) + WORLD_TINT[2] * mix
            px[x, y] = (int(min(255, max(0, r))), int(min(255, max(0, g))), int(min(255, max(0, b))), a)
    return im


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    def opt(name, d):
        return float(sys.argv[sys.argv.index("--" + name) + 1]) if "--" + name in sys.argv else d

    tone(Image.open(args[0]), opt("sat", 0.72), opt("val", 0.92), opt("mix", 0.10)).save(args[1])
    print("->", args[1])