@echo off
cd /d D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift
set GODOT="D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
%GODOT% --headless --path . -s res://_mdtest/camera_band_check.gd > lab\_out_band.txt 2>&1
exit /b %ERRORLEVEL%