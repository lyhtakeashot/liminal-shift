@echo off
rem window-mode launcher: lab\_shot.cmd <outfile> <godot args...>
rem Same trap as _run.cmd: `%*` ignores `shift`, so the outfile leaks into Godot's
rem args. Collect manually.
setlocal
cd /d "%~dp0.."
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
set "OUT=%~1"
shift
set "ARGS="
:collect
if "%~1"=="" goto run
set ARGS=%ARGS% %1
shift
goto collect
:run
"%GD%" --path . %ARGS% > "%OUT%" 2>&1
echo EXIT=%ERRORLEVEL%