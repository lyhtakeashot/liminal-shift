@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
for %%f in (field_walk_check furniture_solid_check door_walk_check interior_check) do (
  "%GD%" --headless --path . -s res://_mdtest/%%f.gd > lab\_v_%%f.txt 2>&1
)
"%GD%" --headless --path . -s res://lab/_greybox.gd > lab\_v_greybox.txt 2>&1
echo ALLDONE
