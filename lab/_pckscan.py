import sys,io
sys.stdout.reconfigure(encoding="utf-8")
for f in ["build/windows/shift.exe","build/web/index.pck"]:
    data=open(f,"rb").read()
    for name in [b"hero_sheet_64.png", b"cover_plain_1260x1000.png", b"floor_a5.png", b"props_extra.json"]:
        print(f.split('/')[-1], name.decode(), data.count(name))
