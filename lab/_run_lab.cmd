@echo off
rem usage: _run_lab.cmd <lab-script-name>   (runs res://lab/<name>.gd)
set GD="D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
cd /d "%~dp0.."
%GD% --headless --path . -s res://lab/%1.gd > lab\_o_%1.txt 2>&1
echo LAB=%1 EXIT=%ERRORLEVEL%