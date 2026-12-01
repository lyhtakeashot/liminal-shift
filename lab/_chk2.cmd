@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path "%~dp0.." --check-only --script res://scripts/world_view.gd > "%~dp0_chk2.txt" 2>&1
echo CHK_EXIT=%ERRORLEVEL%