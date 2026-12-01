@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
for %%f in (house_art_check asset_draw_check sort_check greybox_check) do (
  "%GD%" --headless --path . -s res://_mdtest/%%f.gd > lab\_v4_%%f.txt 2>&1
)
"%GD%" --path . -s res://lab/_tree_shot.gd > lab\_out_treeshot.txt 2>&1
echo DONE4
