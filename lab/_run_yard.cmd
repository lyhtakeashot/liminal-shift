@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://lab/_yard_probe.gd > lab\_out_yard.txt 2>&1
echo YARD_EXIT=%ERRORLEVEL%
