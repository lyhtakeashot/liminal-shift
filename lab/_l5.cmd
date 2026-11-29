@echo off
rem L5 batch: the eight suites named in the l10n task spec. Pure ASCII on purpose.
setlocal enabledelayedexpansion
cd /d "%~dp0.."
set "GD=D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
if exist lab\_l10n_l5.txt del lab\_l10n_l5.txt
for %%N in (greybox_check diary_check hearsay_check ending_wire_check npc_check sort_check asset_draw_check scene_bake_check) do (
  echo [%%N]>> lab\_l10n_l5.txt
  "%GD%" --headless --path . -s res://_mdtest/%%N.gd >> lab\_l10n_l5.txt 2>&1
  echo EXIT_%%N=!ERRORLEVEL!>> lab\_l10n_l5.txt
)
echo L5_BATCH_DONE>> lab\_l10n_l5.txt
