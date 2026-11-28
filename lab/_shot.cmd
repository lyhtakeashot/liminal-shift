@echo off
rem window-mode launcher: lab\_shot.cmd <outfile> <godot args...>
rem Same reason as _run.cmd: keep pure ASCII, never use cmd /c "..." from pwsh.
setlocal
cd /d "%~dp0.."
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
set "OUT=%~1"
shift
"%GD%" --path . %* > "%OUT%" 2>&1
echo EXIT=%ERRORLEVEL%