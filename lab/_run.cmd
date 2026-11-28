@echo off
rem v8 generic launcher: lab\_run.cmd <outfile> <godot args...>
rem NOTE 1: keep this file pure ASCII -- cmd.exe reads .cmd as GBK and mangles UTF-8.
rem NOTE 2: `%*` does NOT respect `shift`, so the outfile used to leak into Godot's
rem         argument list (that is what made `--export-release` fail at _close with
rem         "Safe save failed": the extra positional arg was taken as the export path).
rem         Collect the remaining args manually instead.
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
"%GD%" --headless --path . %ARGS% > "%OUT%" 2>&1
echo EXIT=%ERRORLEVEL%