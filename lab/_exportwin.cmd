@echo off
"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path . --export-release "Windows Desktop" build\windows\shift.exe > lab\_out_exportwin.txt 2>&1
echo EXPORT_EXIT=%ERRORLEVEL%