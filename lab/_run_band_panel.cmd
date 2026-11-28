@echo off
cd /d D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift
set GODOT="D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
%GODOT% --path . -s res://lab/_shot_band_panel.gd > lab\_out_band_panel.txt 2>&1
exit /b %ERRORLEVEL%