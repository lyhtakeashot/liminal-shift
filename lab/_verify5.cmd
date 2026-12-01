@echo off
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
for %%f in (phasing_check npc_check door_walk_check scene_bake_check furn_check l10n_check interior_check furniture_solid_check field_walk_check) do (
  "%GD%" --headless --path . -s res://_mdtest/%%f.gd > lab\_v5_%%f.txt 2>&1
)
"%GD%" --path . -s res://_mdtest/tile_wire_check.gd > lab\_v5_tile_wire.txt 2>&1
echo DONE5
