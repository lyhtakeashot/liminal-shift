import io,re,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/timeline.gd"
s=io.open(p,encoding="utf-8").read()
i=s.find("func furniture_free")
seg=s[i:i+1800]
print(seg[:1500])
