import io
p = 'lab/_dress_v5_map.py'
s = io.open(p, encoding='utf-8').read()
s = s.replace("H = ih + PAD * 2 + 54", "H = ih + PAD * 2 + 84")
s = s.replace("((18, 20, 18), RING_EDGE, '边界环轮廓：闭环，无缺口'),",
              "((18, 20, 18), RING_EDGE, '边界环轮廓：闭环（北段靠河/既有实心）'),")
s = s.replace("('环内缘缓冲', '中位 8 格；%d/%d 格内缘被内容夹到 1~3 格（报告 §5.2）'",
              "('环内缘缓冲', '中位 8 格；%d/%d 格被内容夹到 1~3 格'")
s = s.replace("        dr.text((PAD, ih + PAD + 16),", "        dr.text((PAD, ih + PAD + 40),")
old = """        dr.text((PAD, 18 + 34),
                '坐标单位：格（1 格 = 32px）｜下轴 = gx 列（0..149），左轴 = gy 行（0..111）',
                fill=(140, 140, 132), font=f17)"""
new = """        dr.text((lx, ly + 6),
                '坐标单位：格（1 格 = 32px）｜下轴 = gx，左轴 = gy',
                fill=(140, 140, 132), font=f17)"""
assert old in s
s = s.replace(old, new)
s = s.replace("""        p = os.path.join(OUT, 'v5_%s.png' % f['id'])
        img.save(p)
        print(p, img.size)""", """        p = os.path.join(OUT, 'v5_%s.png' % f['id'])
        img.save(p)
        short = os.path.join(OUT, 'v5_a%d.png' % (doc['frames'].index(f) + 1))
        img.save(short)
        print(p, short, img.size)""")
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('patched')