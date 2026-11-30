import sys
sys.stdout.reconfigure(encoding="utf-8")
data=open("build/windows/shift.exe","rb").read()
keys=["hero_sheet_64.png","cover_plain_1260x1000.png","niche_1x4.png","props_extra.json",
      "houses_data.json","voice_map.json","l10n_en.gd","frames.json","floor_a5.png",
      "NotoSansSC-VF.ttf","shift_icon"]
for k in keys:
    print(f"{k:32s} {data.count(k.encode())}")
for bad in ["lab/_shots","美术资产","_mdtest","_exportwin"]:
    print(f"[leak?] {bad:20s} {data.count(bad.encode())}")
print("SIZE_MB", round(len(data)/1048576,1))
