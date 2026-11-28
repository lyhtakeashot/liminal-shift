@echo off
rem usage: _run_one.cmd <script_basename_without_gd>
cd /d D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift
set GODOT="D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
%GODOT% --headless --path . -s res://_mdtest/%1.gd > lab\_out_%1.txt 2>&1
exit /b %ERRORLEVEL%