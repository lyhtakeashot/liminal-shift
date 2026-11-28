import sys,json
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
b=open(p,"rb").read()
if b.startswith(b"\xef\xbb\xbf"):
    b=b[3:]; open(p,"wb").write(b); print("BOM stripped")
d=json.loads(b.decode("utf-8"))
for f in d["frames"]:
    n=[s for s in f["shapes"] if s.get("label")=="崖"]
    print(f["id"],"cliff shapes",len(n),"rect fills",sum(1 for s in n if s.get("type")=="rect"))
