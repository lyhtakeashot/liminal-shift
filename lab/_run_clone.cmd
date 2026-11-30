@echo off
rem run a check inside the exported-copy tree: lab\_run_clone.cmd <outfile> <args...>
setlocal
cd /d "%~dp0.."
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
set "OUT=%~1"
shift
"%GD%" --headless --path lab\_clonecheck %* > "%OUT%" 2>&1
echo EXIT=%ERRORLEVEL%
