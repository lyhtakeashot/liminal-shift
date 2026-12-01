@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --path . -s res://lab/_clue_hint_shot.gd > lab\_out_clue.txt 2>&1
echo CLUE_EXIT=%ERRORLEVEL%
