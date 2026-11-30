import sys, json, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
spec = importlib.util.spec_from_file_location("gs", r"_ref/art/gen/_gen_shells.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
houses = {h["id"]: h for h in json.load(open(r"_ref/houses/houses_data.json", encoding="utf-8"))}
hs = houses["shen_a5"]
X0,Y0,X1,Y1 = hs["lot"]
grid = m.build_grid(hs)
gx,gy = 29,33
print("lot", hs["lot"], "gate", hs.get("gate"), "doors", hs.get("doors"))
print("char at (29,33):", grid[gy-Y0][gx-X0])
print("char at (26,24):", grid[24-Y0][26-X0])
print("char at (29,32):", grid[32-Y0][29-X0])
# 统计 G 格
gs=[(X0+i, Y0+j) for j,row in enumerate(grid) for i,ch in enumerate(row) if ch=="G"]
print("G cells:", gs)
# draw_gate 用到的颜色
import inspect
print(inspect.getsource(m.draw_gate))
