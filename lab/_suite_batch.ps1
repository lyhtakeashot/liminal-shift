# 2026-11-29 regression batch. ASCII only: Windows PowerShell 5.1 reads a UTF-8
# file without BOM as ANSI, so Chinese comments here would turn into garbage.
# Window-only suites (must use lab\_shot.cmd): interior_dark_check, interior_frame_switch_check
# title_check needs user:// write access (blocked in this sandbox, FileAccess err=12):
#   lab/_out_uwrite.txt
$ErrorActionPreference = 'Continue'
Set-Location 'D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift'
$exe = 'D:\steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe'
$skip = @('interior_dark_check', 'interior_frame_switch_check')
$sum = 'lab\_suite_summary.txt'
Remove-Item $sum -ErrorAction SilentlyContinue
foreach ($f in (Get-ChildItem _mdtest\*_check.gd | Sort-Object Name)) {
	$n = $f.BaseName
	if ($skip -contains $n) { continue }
	cmd /c "`"$exe`" --headless --path . -s res://_mdtest/$n.gd > lab\_out_$n.txt 2>&1"
	$code = $LASTEXITCODE
	$lines = @(Get-Content "lab\_out_$n.txt" -Encoding UTF8 | Where-Object { $_.Trim() -ne '' })
	$last = ''
	if ($lines.Count -gt 0) { $last = $lines[-1].Trim() }
	$m = [regex]::Match($last, 'fails=(\d+)')
	$fails = '?'
	if ($m.Success) { $fails = $m.Groups[1].Value }
	$err = ''
	foreach ($l in $lines) { if ($l -match 'SCRIPT ERROR') { $err = ' SCRIPT_ERROR'; break } }
	"$n`texit=$code`tfails=$fails$err`t$last" | Out-File $sum -Append -Encoding UTF8
	Write-Host "$n`texit=$code`tfails=$fails$err"
}
'SUITE_BATCH_DONE' | Out-File $sum -Append -Encoding UTF8
Write-Host 'SUITE_BATCH_DONE'