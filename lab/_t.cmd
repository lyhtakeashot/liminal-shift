@echo off
setlocal
set PRJ=D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift
set GODOT="D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
if /i "%~1"=="win" goto win
set MODE=--headless
goto run
:win
set MODE=
:run
%GODOT% %MODE% --path "%PRJ%" -s "res://%~2" > "%PRJ%\lab\_o.txt" 2>&1
echo TEST_EXIT=%ERRORLEVEL%
type "%PRJ%\lab\_o.txt"
