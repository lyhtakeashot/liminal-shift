@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://_mdtest/asset_draw_check.gd > lab\_o_a.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/camera_axis_check.gd > lab\_o_b.txt 2>&1
