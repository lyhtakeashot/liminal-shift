import sys
sys.stdout.reconfigure(encoding="utf-8")
p="lab/_edge_shot.gd"
s=open(p,encoding="utf-8").read()
s=s.replace('\t_go(70, 86)','\t_go(132, 52)')
s=s.replace('\t_go(24, 92)','\t_go(70, 93)')
s=s.replace('edge_south_band.png','edge_east_off.png')
s=s.replace('edge_sw_corner.png','edge_south_off.png')
open(p,"w",encoding="utf-8",newline="\n").write(s)
print("coords updated")
