@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://_mdtest/l10n_check.gd > lab\_v6_l10n.txt 2>&1
echo DONE6
