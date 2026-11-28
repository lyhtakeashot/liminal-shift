@echo off
rem v7 generic launcher: lab\_run.cmd <outfile> <godot args...>
rem NOTE: keep this file pure ASCII -- cmd.exe reads .cmd as GBK and mangles UTF-8.
rem Why not `cmd /c "..."` from pwsh: the inner quotes get re-parsed, and the
rem redirect silently does not run (you then read the PREVIOUS out file).
setlocal
cd /d "%~dp0.."
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
set "OUT=%~1"
shift
"%GD%" --headless --path . %* > "%OUT%" 2>&1
echo EXIT=%ERRORLEVEL%