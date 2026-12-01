@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . --quit-after 60 > lab\_boot.txt 2>&1
echo EXIT=%ERRORLEVEL%>> lab\_boot.txt
