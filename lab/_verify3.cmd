@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
for %%f in (interior_scope_check camera_zoom_check camera_jitter_check camera_axis_check interior_ring_check interior_zone_check house_art_check asset_draw_check sort_check) do (
  "%GD%" --headless --path . -s res://_mdtest/%%f.gd > lab\_v3_%%f.txt 2>&1
)
"%GD%" --headless --path . -s res://_mdtest/greybox_check.gd > lab\_v3_greybox.txt 2>&1
echo DONE3
