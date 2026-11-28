@echo off
rem v7 windowed launcher (needed for framebuffer capture; --headless has no render).
rem lab\_run_win.cmd <outfile> <godot args...>
rem NOTE: keep this file pure ASCII -- cmd.exe reads .cmd as GBK and mangles UTF-8.
setlocal
cd /d "%~dp0.."
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
set "OUT=%~1"
shift
"%GD%" --path . --rendering-driver opengl3 %* > "%OUT%" 2>&1
echo EXIT=%ERRORLEVEL%