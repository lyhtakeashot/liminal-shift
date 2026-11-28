import sys,json
sys.stdout.reconfigure(encoding="utf-8")
raw=open("data/frames.json",encoding="utf-8").read()
i=raw.find('"hotspots"')
print(repr(raw[i-400:i+30]))
