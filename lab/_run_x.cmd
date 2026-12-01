@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://_mdtest/door_check.gd > lab\_x1.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/asset_draw_check.gd > lab\_x2.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/sort_check.gd > lab\_x3.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/furn_check.gd > lab\_x4.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/phasing_check.gd > lab\_x5.txt 2>&1
