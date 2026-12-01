@echo off
rem Pre-ship gate: a duplicate dict key in l10n_en.gd is a PARSE error, which kills
rem the whole L10n autoload and every check that depends on it. Catch it here.
setlocal
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --check-only --script res://scripts/l10n_en.gd > lab\_pre_en.txt 2>&1
findstr /C:"Parse Error" lab\_pre_en.txt >nul && (echo PRESHIP_FAIL l10n_en_parse & exit /b 1)
"%GD%" --headless --path . --quit-after 60 > lab\_pre_boot.txt 2>&1
findstr /C:"SCRIPT ERROR" lab\_pre_boot.txt >nul && (echo PRESHIP_FAIL boot_script_error & exit /b 1)
findstr /C:"Parse Error" lab\_pre_boot.txt >nul && (echo PRESHIP_FAIL boot_parse_error & exit /b 1)
echo PRESHIP_OK
