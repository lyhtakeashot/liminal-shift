@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://_mdtest/interior_zone_check.gd > lab\_v1.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/interior_ring_check.gd > lab\_v2.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/door_walk_check.gd > lab\_v3.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/greybox_check.gd > lab\_v4.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/scene_bake_check.gd > lab\_v5.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/interior_check.gd > lab\_v6.txt 2>&1
