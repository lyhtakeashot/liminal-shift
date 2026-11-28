import sys,json
sys.stdout.reconfigure(encoding="utf-8")
raw=open("data/frames.json",encoding="utf-8").read()
d=json.loads(raw)
for ind in (2,):
    out=json.dumps(d,ensure_ascii=False,indent=ind)
    print("indent",ind,"identical:",out==raw,"rawlen",len(raw),"outlen",len(out))
    if out!=raw:
        # 找第一个差异位置
        for i,(a,b) in enumerate(zip(raw,out)):
            if a!=b:
                print("first diff at",i,repr(raw[i-40:i+40]),"||",repr(out[i-40:i+40])); break
