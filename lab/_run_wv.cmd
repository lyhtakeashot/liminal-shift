@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --check-only --script res://scripts/world_view.gd > lab\_o_wv.txt 2>&1
