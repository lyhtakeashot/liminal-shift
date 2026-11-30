import sys
sys.stdout.reconfigure(encoding="utf-8")
data=open(r"build\windows\shift.exe","rb").read()
keys=["hero_sheet_64.png","cover_plain_1260x1000.png","niche_1x4.png","props_extra.json",
      "houses_data.json","voice_map.json","l10n_en.gd","frames.json","floor_a5.png",
      "NotoSansSC-VF.ttf","ground_a1_tiles.png","minimap_a5_2026.png","en/a1_bang_0.wav"]
for k in keys:
    print(f"{k:28s} {data.count(k.encode())}")
print("--- 泄漏检查（应为 0）---")
for k in ["美术资产","_mdtest","lab/_shots","_archive"]:
    print(f"{k:12s} {data.count(k.encode())}")
print("size", len(data))
