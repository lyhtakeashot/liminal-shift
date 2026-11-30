import sys
sys.stdout.reconfigure(encoding="utf-8")
p="_ref/houses/houses_data.json"
s=open(p,encoding="utf-8").read()
i=s.find('"id": "shen_a5"')
if i < 0: i = s.find('"shen_a5"')
seg=s[i:i+2500]
j=seg.find('"doors"')
print(repr(seg[j:j+120]))
k=seg.find('"gate"')
print(repr(seg[k:k+120]))
