@echo off
set F3_TAG=%~1
if "%F3_TAG%"=="" set F3_TAG=now
"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path "%~dp0.." -s res://lab/_f3_shot.gd