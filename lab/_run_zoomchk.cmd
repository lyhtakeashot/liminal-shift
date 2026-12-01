@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://_mdtest/camera_zoom_check.gd > lab\_z1.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/camera_axis_check.gd > lab\_z2.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/camera_check.gd > lab\_z3.txt 2>&1
