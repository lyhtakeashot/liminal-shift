@echo off
rem usage: _run_chk.cmd <mdtest-name>
set GD="D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
cd /d "%~dp0.."
%GD% --headless --path . -s res://_mdtest/%1.gd > lab\_o_%1.txt 2>&1
echo CHK=%1 EXIT=%ERRORLEVEL%