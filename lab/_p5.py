import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_npc_auth5.py"
t=open(p,encoding="utf-8").read()
old='''                c = ramp[3 - k]
                px[x, y] = (c[0], c[1], c[2], 255)'''
new='''                # 内描边：与不同材质/空相邻时压暗一阶（像素画的标准做法）
                rim = False
                for dx2, dy2 in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx2, ny2 = x + dx2, y + dy2
                    mm = self.m[ny2][nx2] if 0 <= nx2 < W and 0 <= ny2 < H else None
                    if mm != m:
                        rim = True
                        break
                if rim and k < 3:
                    k += 1
                # 布料褶皱：低密度确定性散点，压暗一阶
                elif (x * 3 + y * 5) % 11 == 0 and k < 3:
                    k += 1
                c = ramp[3 - k]
                px[x, y] = (c[0], c[1], c[2], 255)'''
assert old in t
t=t.replace(old,new)
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched rim+crease")
