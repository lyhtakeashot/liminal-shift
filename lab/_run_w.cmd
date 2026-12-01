@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
"%GD%" --headless --path . -s res://_mdtest/door_check.gd > lab\_w1.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/house_variant_check.gd > lab\_w2.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/yard_entry_check.gd > lab\_w3.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/furn_cache_check.gd > lab\_w4.txt 2>&1
"%GD%" --headless --path . -s res://_mdtest/niche_hidden_check.gd > lab\_w5.txt 2>&1
