@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://lab/_room_probe.gd > lab\_out_room.txt 2>&1
