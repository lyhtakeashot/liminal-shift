import sys, re
sys.stdout.reconfigure(encoding="utf-8")
data=open("build/windows/shift.exe","rb").read()
for k in [b"tree_a1.png", b"tree_a2.png", b"tree_a3.png", b"tree_a4.png", b"tree_a5.png", b"tree_a4", b"tree_a5"]:
    print(k.decode(), data.count(k))
