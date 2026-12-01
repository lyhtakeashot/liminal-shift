@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --check-only --script res://scripts/l10n_en.gd > lab\_chk_en.txt 2>&1
echo EXIT=%ERRORLEVEL%>> lab\_chk_en.txt
