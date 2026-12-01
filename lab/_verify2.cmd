@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
for %%f in (camera_jitter_check camera_zoom_check camera_axis_check camera_check interior_zone_check interior_ring_check) do (
  "%GD%" --headless --path . -s res://_mdtest/%%f.gd > lab\_v2_%%f.txt 2>&1
)
"%GD%" --headless --path . -s res://_mdtest/greybox_check.gd > lab\_v2_greybox.txt 2>&1
echo DONE2
