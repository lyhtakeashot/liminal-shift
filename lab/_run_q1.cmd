@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://_mdtest/asset_draw_check.gd > lab\_o_a.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/sort_check.gd > lab\_o_b.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/furn_check.gd > lab\_o_c.txt 2>&1
