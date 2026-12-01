@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://lab/_grid_dump.gd > lab\_out_grid.txt 2>&1
