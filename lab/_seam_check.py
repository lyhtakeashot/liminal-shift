# 序号：检查南北车道与环道在格级别的接缝（是否有格子谁都不覆盖）
# 只读 frames.json，不写任何东西。
import json

fr = json.load(open('data/frames.json', 'r', encoding='utf-8'))


def inside(pt, poly):
    x, y = pt
    n = len(poly)
    c = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y):
            xin = (xj - xi) * (y - yi) / (yj - yi) + xi
            if x < xin:
                c = not c
        j = i
    return c


for fi in (3, 4):
    f = fr['frames'][fi]
    print('=== frame %d %s ===' % (fi, f.get('id')))
    lane_n = f['shapes'][4]['points']
    lane_s = f['shapes'][5]['points']
    ring = f['shapes'][6]['points']
    print('lane_n=%s' % lane_n)
    print('lane_s=%s' % lane_s)
    holes = []
    for gy in range(38, 48):
        row = ''
        for gx in range(60, 70):
            c = (gx * 32 + 16, gy * 32 + 16)
            a = inside(c, lane_n)
            b = inside(c, lane_s)
            r = inside(c, ring)
            if a and r or b and r:
                row += 'X'   # 两者都盖到（重叠）
            elif a or b:
                row += 'L'   # 只有车道
            elif r:
                row += 'R'   # 只有环道
            else:
                row += '.'
                if 38 <= gy <= 48 and 60 <= gx <= 70:
                    holes.append((gx, gy))
        print('gy=%2d %s' % (gy, row))
    print('未覆盖格（gx,gy）= %s' % holes)
    print('图例 L=只有车道 R=只有环道 X=重叠 .=都没盖到（地面）')