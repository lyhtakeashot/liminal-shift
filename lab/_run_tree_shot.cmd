@echo off
set GD="D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
cd /d "%~dp0.."
%GD% --path . -s res://lab/_tree_shot.gd > lab\_o_treeshot.txt 2>&1
echo TREE_SHOT_EXIT=%ERRORLEVEL%