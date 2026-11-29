@echo off
rem Web export helper. Keep pure ASCII: cmd.exe reads .cmd as GBK.
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . --export-release "Web" build\web\index.html > lab\_out_exportweb.txt 2>&1
echo EXPORT_EXIT=%ERRORLEVEL%