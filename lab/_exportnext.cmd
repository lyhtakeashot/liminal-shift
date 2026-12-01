@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . --export-release "Windows Desktop" build\windows_next\shift.exe > lab\_out_export2.txt 2>&1
echo EXPORT_EXIT=%ERRORLEVEL%
