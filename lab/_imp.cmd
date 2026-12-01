@echo off
cd /d D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift
"D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path "D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift" --import > lab\_o.txt 2>&1
echo IMPORT_EXIT=%ERRORLEVEL%
