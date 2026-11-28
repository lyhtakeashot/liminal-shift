import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/camera_rig.gd"
s=open(p,encoding="utf-8").read()
bad="\nc.y = clampf("
good="\n\t\tc.y = clampf("
assert bad in s, "pattern not found"
s=s.replace(bad,good,1)
s=s.replace("## 世界不够高、卡到南沿也满足不了时，宁可让相机滑出南沿（露边由 _draw 续底色）。",
            "## 世界不够高、卡到南沿也满足不了时，也不再滑出南沿（滑出会露出地图外的底色）。")
open(p,"w",encoding="utf-8",newline="\n").write(s)
print("fixed indent")
